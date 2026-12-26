"""The steps from a question to a checked answer: search, rerank, read, answer, check citations."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from time import perf_counter
from typing import Annotated, Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from rag.answer.format import Answer
from rag.answer.prompt import MAX_OUTPUT, SYSTEM, write_prompt
from rag.models.interface import ChatModel, ModelUnavailableError
from rag.search.access import Scope
from rag.search.interface import Chunk, SearchHit, SearchIndex
from rag.search.rerank import rerank
from rag.search.search import DEPTH, KEPT, hybrid, keep, read_more, search

CALLS = 2
"""The most answer calls for one question."""
REFUSED = "Your last reply was refused: "
REFUSAL = "I couldn't find this in the documents you can access."


@dataclass(frozen=True)
class Statement:
    text: str
    citations: tuple[int, ...]
    """Numbers of the sources, counting from 1."""
    conflict: bool


@dataclass(frozen=True)
class Result:
    statements: tuple[Statement, ...] = ()
    sources: tuple[Chunk, ...] = ()
    refused: Literal["nothing found", "not in the documents", "bad citations"] | None = None

    @property
    def text(self) -> str:
        """Without the source numbers."""
        return " ".join(s.text for s in self.statements) if self.statements else REFUSAL


def _add(old: dict[str, float], new: dict[str, float]) -> dict[str, float]:
    return old | {step: old.get(step, 0.0) + seconds for step, seconds in new.items()}


class State(TypedDict, total=False):
    question: str
    typed: str | None
    """The question before it was rewritten, if it was."""
    earlier: Sequence[str]
    """Documents that the earlier answers cited, for a rewritten question. The last ones first."""
    vector: Sequence[float]
    hits: list[SearchHit]
    draft: Answer | None
    calls: int
    problem: str | None
    result: Result
    seconds: Annotated[dict[str, float], _add]


def citation_problem(draft: Answer, chunks: int) -> str | None:
    """Why this draft can't be shown. None if every claim cites chunks from the prompt."""
    known = {f"c{number}" for number in range(1, chunks + 1)}
    if draft.answerable and not draft.claims:
        return "answerable was true, but there were no claims."
    for claim in draft.claims:
        if not claim.text.strip():
            return "a claim had no text."
        if not claim.chunk_ids:
            return "a claim had no chunk ID."
        if not known.issuperset(claim.chunk_ids):
            return f"a claim cited a chunk that doesn't exist. The last chunk is c{chunks}."
    return None


def to_result(draft: Answer, chunks: Sequence[Chunk]) -> Result:
    """Number the cited chunks in the order in which they are first cited."""
    order = dict.fromkeys(chunk_id for claim in draft.claims for chunk_id in claim.chunk_ids)
    number = {chunk_id: n for n, chunk_id in enumerate(order, start=1)}
    return Result(
        tuple(
            Statement(
                claim.text.strip(),
                tuple(dict.fromkeys(number[chunk_id] for chunk_id in claim.chunk_ids)),
                claim.conflict,
            )
            for claim in draft.claims
        ),
        tuple(chunks[int(chunk_id[1:]) - 1] for chunk_id in order),
    )


def build(
    index: SearchIndex,
    scope: Scope,
    embed: Callable[[str], Sequence[float]],
    reranker: ChatModel,
    model: ChatModel,
    limit: int = KEPT,
    keyword_only: bool = False,
) -> Any:  # noqa: ANN401
    """The graph for one user. No step can change the scope, because it isn't in the state.

    `keyword_only` is the simple setup we compare with: the best keyword chunks, straight to the
    answer. The app never uses it.
    """

    def timed(name: str, step: Callable[[State], State]) -> Callable[[State], State]:
        def run(state: State) -> State:
            start = perf_counter()
            changes = step(state)
            return changes | {"seconds": {name: perf_counter() - start}}  # type: ignore[return-value]

        return run

    def do_search(state: State) -> State:
        if keyword_only:
            return {"hits": search(index, scope, text=state["question"], limit=DEPTH), "calls": 0}
        question, vector = state["question"], embed(state["question"])
        return {"hits": hybrid(index, scope, question, vector), "vector": vector, "calls": 0}

    def do_rerank(state: State) -> State:
        if keyword_only:
            return {}
        return {"hits": rerank(reranker, state["question"], state["hits"])}

    def do_read(state: State) -> State:
        if keyword_only:
            return {"hits": keep(state["hits"], limit)}
        earlier = state.get("earlier", ())
        return {"hits": read_more(index, scope, state["vector"], state["hits"], limit, earlier)}

    def do_answer(state: State) -> State:
        chunks, calls = [hit.chunk for hit in state["hits"]], state["calls"] + 1
        try:
            reply = model.complete(
                system=SYSTEM,
                prompt=write_prompt(
                    state["question"], chunks, state.get("problem"), state.get("typed")
                ),
                schema=Answer.model_json_schema(),
                max_output_tokens=MAX_OUTPUT,
            )
            draft = Answer.model_validate_json(reply.text, strict=True)
        except ModelUnavailableError:
            if calls == CALLS:
                raise
            return {"draft": None, "calls": calls}
        except ValidationError:
            if calls == CALLS:
                raise ModelUnavailableError("The reply has the wrong format") from None
            problem = (
                f"{REFUSED}it wasn't complete JSON in the right format. Give fewer, shorter claims."
            )
            return {"draft": None, "calls": calls, "problem": problem}
        return {"draft": draft, "calls": calls}

    def do_check(state: State) -> State:
        draft, chunks = state["draft"], [hit.chunk for hit in state["hits"]]
        if draft is None:
            return {}
        if not draft.answerable:
            return {"result": Result(refused="not in the documents")}
        if problem := citation_problem(draft, len(chunks)):
            if state["calls"] < CALLS:
                return {"problem": REFUSED + problem}
            return {"result": Result(refused="bad citations")}
        return {"result": to_result(draft, chunks)}

    graph = StateGraph(State)
    graph.add_node("search", timed("search", do_search))
    graph.add_node("nothing", lambda _: {"result": Result(refused="nothing found")})
    graph.add_node("rerank", timed("rerank", do_rerank))
    graph.add_node("read", timed("read", do_read))
    graph.add_node("answer", timed("answer", do_answer))
    graph.add_node("check", do_check)
    graph.add_edge(START, "search")
    graph.add_conditional_edges("search", lambda state: "rerank" if state["hits"] else "nothing")
    graph.add_edge("nothing", END)
    graph.add_edge("rerank", "read")
    graph.add_edge("read", "answer")
    graph.add_edge("answer", "check")
    graph.add_conditional_edges("check", lambda state: END if "result" in state else "answer")
    return graph.compile()
