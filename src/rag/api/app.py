"""The API. It is the security boundary: it checks the token and builds the user's access."""

import asyncio
import logging
from collections.abc import Awaitable, Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from dataclasses import dataclass
from datetime import UTC, datetime
from secrets import token_hex
from time import perf_counter
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, StrictBool, StringConstraints
from starlette.exceptions import HTTPException

from rag import logs
from rag.answer.followup import TURNS, Turn, last_cited, rewrite
from rag.answer.graph import REFUSAL, Result, build
from rag.api.answers import Answers, Saved
from rag.api.history import History, SavedTurn, still_fine
from rag.api.limits import LimitError, Limits
from rag.api.login import InvalidTokenError, NoRoleError, TokenVerifier, User
from rag.models.interface import ChatModel
from rag.models.meter import Meter
from rag.models.spending import Price, SpendingError
from rag.search.access import AccessError, user_scope
from rag.search.interface import Chunk, SearchIndex
from rag.search.rerank import usable
from rag.search.search import fingerprint

log = logging.getLogger("rag.api")
LONGEST_QUESTION = 1000
LONGEST_BODY = 16_000
EXCERPT = 300
SECONDS = 60
AT_ONCE = 30
"""Questions one server works on at the same time. The others wait."""


@dataclass(frozen=True)
class Services:
    """Everything the API uses from outside. Tests pass fakes."""

    login: TokenVerifier
    users: Mapping[str, Any]
    index: SearchIndex
    embed: Callable[[str], Sequence[float]]
    reranker: ChatModel
    model: ChatModel
    price: Price
    limits: Limits
    answers: Answers
    history: History


CONVERSATION = r"^c_[0-9a-f]{16}$"
GONE = "This answer is no longer available."


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=LONGEST_QUESTION),
    ]
    conversation_id: Annotated[str, StringConstraints(pattern=CONVERSATION)] | None = None
    """None starts a new conversation."""


class Rating(BaseModel):
    model_config = ConfigDict(extra="forbid")

    trace_id: Annotated[str, StringConstraints(pattern=r"^t_[0-9a-f]{16}$")]
    helpful: StrictBool | None
    """None takes the rating back."""


class StatementOut(BaseModel):
    text: str
    citations: list[int]
    conflict: bool


class SourceOut(BaseModel):
    n: int
    title: str
    source: str
    container: str
    updated_at: str | None
    excerpt: str


class AnswerOut(BaseModel):
    conversation_id: str | None
    """None if a new conversation couldn't be saved."""
    trace_id: str
    answerable: bool
    answer: list[StatementOut]
    sources: list[SourceOut]


class TurnOut(BaseModel):
    question: str
    answer: str
    available: bool


class ConversationOut(BaseModel):
    conversation_id: str
    turns: list[TurnOut]


class ApiError(Exception):
    def __init__(self, status: int, code: str) -> None:
        super().__init__(code)
        self.status, self.code = status, code


def _source(n: int, chunk: Chunk) -> SourceOut:
    day = chunk.updated_at or chunk.created_at
    # The first line of a chunk repeats the title.
    text = chunk.text.partition("\n")[2].strip() or chunk.text
    return SourceOut(
        n=n,
        title=chunk.title,
        source=chunk.source,
        container=chunk.container,
        updated_at=datetime.fromtimestamp(day, UTC).strftime("%Y-%m-%d") if day else None,
        excerpt=text if len(text) <= EXCERPT else text[:EXCERPT].rstrip() + "…",
    )


def _answer_out(conversation_id: str | None, trace_id: str, result: Result) -> AnswerOut:
    """Every refusal looks the same, so it can't hint that a hidden document exists."""
    if not result.statements:
        refusal = StatementOut(text=REFUSAL, citations=[], conflict=False)
        return AnswerOut(
            conversation_id=conversation_id,
            trace_id=trace_id,
            answerable=False,
            answer=[refusal],
            sources=[],
        )
    return AnswerOut(
        conversation_id=conversation_id,
        trace_id=trace_id,
        answerable=True,
        answer=[
            StatementOut(text=s.text, citations=list(s.citations), conflict=s.conflict)
            for s in result.statements
        ],
        sources=[_source(n, chunk) for n, chunk in enumerate(result.sources, start=1)],
    )


def create_app(services: Services, seconds: float = SECONDS) -> FastAPI:
    # No documentation pages: they would tell a stranger how to call the API.
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    # Questions mostly wait for the models. Python's own pool has only 6 threads on 2 CPUs.
    pool = ThreadPoolExecutor(AT_ONCE, "question")

    @app.middleware("http")
    async def first(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request.state.trace_id = f"t_{token_hex(8)}"
        logs.trace.set(request.state.trace_id)
        size = request.headers.get("content-length", "")
        if request.method == "POST" and not (size.isdigit() and int(size) <= LONGEST_BODY):
            return failed(request, 422, "invalid_request")
        return await call_next(request)

    def failed(request: Request, status: int, code: str) -> JSONResponse:
        logs.trace.set(request.state.trace_id)
        logs.event(log, "request refused", status=status, code=code)
        return JSONResponse({"error": code, "trace_id": request.state.trace_id}, status)

    @app.exception_handler(ApiError)
    def known(request: Request, error: ApiError) -> JSONResponse:
        return failed(request, error.status, error.code)

    @app.exception_handler(RequestValidationError)
    def invalid(request: Request, _: RequestValidationError) -> JSONResponse:
        return failed(request, 422, "invalid_request")

    @app.exception_handler(HTTPException)
    def other(request: Request, error: HTTPException) -> JSONResponse:
        code = "not_found" if error.status_code == 404 else "invalid_request"
        return failed(request, error.status_code, code)

    def signed_in(
        request: Request,
        header: Annotated[
            HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
        ],
    ) -> User:
        try:
            return services.login.verify(header.credentials if header else "")
        except InvalidTokenError:
            raise ApiError(401, "sign_in_required") from None
        except NoRoleError:
            raise ApiError(403, "no_access") from None
        except Exception as error:
            raise unavailable(request, error) from None

    def unavailable(request: Request, error: BaseException) -> ApiError:
        # Only the type: a message could hold document text, a question or a token.
        logs.trace.set(request.state.trace_id)
        logs.event(log, "request failed", logging.ERROR, error=type(error).__name__)
        return ApiError(503, "try_again")

    def earlier(user: User, conversation_id: str) -> list[SavedTurn]:
        turns = services.history.read(user.id, conversation_id)
        if not turns:
            raise ApiError(404, "not_found")
        return turns

    def answer(user: User, typed: str, conversation_id: str | None, trace_id: str) -> AnswerOut:
        start = perf_counter()
        scope = user_scope(user, services.users)
        turns = earlier(user, conversation_id)[-TURNS:] if conversation_id else []
        services.limits.take(user.id)
        # The rewriter is the reranker's model, with the same short time limit.
        rewriter, reranker, model = (
            Meter(m, services.price) for m in (services.reranker, services.reranker, services.model)
        )
        # Extra spaces shouldn't make it another question for the cache.
        question = searched = " ".join(typed.split())
        steps: dict[str, float] = {}
        before: list[Turn] = []
        if turns:
            fine = still_fine(services.index, scope, turns)
            turns = [turn for turn, ok in zip(turns, fine, strict=True) if ok]
            before = [Turn(t.searched, t.answer, t.cited) for t in turns]
            searched = rewrite(rewriter, question, before)
            steps["rewrite"] = perf_counter() - start
        rewritten = searched != question
        graph = build(services.index, scope, services.embed, reranker, model)
        # If this fails, the amount set aside stays: AWS may have billed the call.
        more = {"typed": question, "earlier": last_cited(before)} if rewritten else {}
        state = graph.invoke({"question": searched} | more)
        result: Result = state["result"]
        dollars = rewriter.cost + reranker.cost + model.cost
        services.limits.settle(dollars)
        seconds = {step: round(s, 3) for step, s in (steps | state["seconds"]).items()}
        seconds["total"] = round(perf_counter() - start, 3)
        try:
            cited = [chunk.key for chunk in result.sources]
            saved = Saved(result.refused, cited, dollars, seconds["total"])
            services.answers.save(user.id, trace_id, saved)
        except Exception as error:  # The answer is still good. It just can't be rated.
            logs.event(log, "answer not saved", logging.ERROR, error=type(error).__name__)
        seen = {hit.chunk.key: fingerprint(hit.chunk) for hit in state["hits"]}
        if rewritten:
            # The rewritten question may hold facts from the earlier answers.
            seen = {key: text for turn in turns for key, text in turn.seen.items()} | seen
        try:
            place = conversation_id or f"c_{token_hex(8)}"
            documents = list(dict.fromkeys(chunk.doc_id for chunk in result.sources))
            turn = SavedTurn(question, searched, result.text, documents, seen)
            services.history.add(user.id, place, turn)
            conversation_id = place
        except Exception as error:  # The next question just can't refer to this one.
            logs.event(log, "turn not saved", logging.ERROR, error=type(error).__name__)
        meters = (rewriter, reranker, model)
        logs.event(
            log,
            "answered",
            user=user.id,
            role=user.role,
            refused=result.refused,
            sources=len(result.sources),
            reranked=any(usable(reply.text) for reply in reranker.replies),
            answer_calls=state["calls"],
            cached=bool(model.replies) and not any(r.input_tokens for r in model.replies),
            follow_up=bool(steps),
            rewritten=rewritten,
            input_tokens=sum(r.input_tokens for m in meters for r in m.replies),
            output_tokens=sum(r.output_tokens for m in meters for r in m.replies),
            usd=float(dollars),
            seconds=seconds,
        )
        return _answer_out(conversation_id, trace_id, result)

    @app.post("/chat")
    async def chat(
        request: Request, user: Annotated[User, Depends(signed_in)], body: Question
    ) -> AnswerOut:
        work = asyncio.get_running_loop().run_in_executor(
            pool,
            copy_context().run,
            answer,
            user,
            body.question,
            body.conversation_id,
            request.state.trace_id,
        )
        try:
            return await asyncio.wait_for(work, seconds)
        except ApiError:
            raise
        except AccessError:
            raise ApiError(403, "no_access") from None
        except (LimitError, SpendingError):
            raise ApiError(429, "limit_reached") from None
        except Exception as error:
            raise unavailable(request, error) from None

    @app.get("/conversations/{conversation_id}")
    def conversation(
        request: Request, user: Annotated[User, Depends(signed_in)], conversation_id: str
    ) -> ConversationOut:
        try:
            scope = user_scope(user, services.users)
            turns = earlier(user, conversation_id)
            fine = still_fine(services.index, scope, turns)
        except ApiError:
            raise
        except AccessError:
            raise ApiError(403, "no_access") from None
        except Exception as error:
            raise unavailable(request, error) from None
        return ConversationOut(
            conversation_id=conversation_id,
            turns=[
                TurnOut(question=t.question, answer=t.answer if ok else GONE, available=ok)
                for t, ok in zip(turns, fine, strict=True)
            ],
        )

    @app.post("/feedback", status_code=204)
    def feedback(request: Request, user: Annotated[User, Depends(signed_in)], body: Rating) -> None:
        try:
            found = services.answers.rate(user.id, body.trace_id, body.helpful)
        except Exception as error:
            raise unavailable(request, error) from None
        if not found:
            raise ApiError(404, "not_found")
        logs.event(log, "rated", answer=body.trace_id, helpful=body.helpful, role=user.role)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
