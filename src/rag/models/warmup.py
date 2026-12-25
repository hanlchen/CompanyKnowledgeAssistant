"""Call each model once per output format, with made-up text.

The first call with a new format can take 90 seconds, and AWS then keeps it for 24 hours. Run this
before an evaluation, a chat session or a deployment. It also checks that replies fit the format.
"""

from collections.abc import Callable
from decimal import Decimal
from time import perf_counter
from typing import Any

from botocore.exceptions import ClientError
from pydantic import BaseModel, ConfigDict, ValidationError

from rag.answer.format import Answer
from rag.models.bedrock import BedrockChatModel, TitanEmbedder, most_tokens
from rag.models.interface import ModelReply, ModelUnavailableError
from rag.models.spending import Allowance, Price, round_up
from rag.search.rerank import SYSTEM as RERANK_SYSTEM
from rag.search.rerank import Picks

MAX_OUTPUT = 400
NOT_APPROVED = "minimax.minimax-m2.5"
"""The rag-dev role must be refused when it calls this model."""

ANSWER_SYSTEM = """Answer only from the chunks. Give every claim the IDs of the chunks behind it.
If the chunks don't answer the question, set answerable to false and give no claims.
Set conflict to true only if chunks disagree about the claim, otherwise false.
Reply with JSON on one line, always with all of these fields:
{"answerable": true, "claims": [{"text": "...", "chunk_ids": ["c7"], "conflict": false}]}"""
# Without the last three lines, the model often left out "conflict". The enforced format doesn't
# allow that, so it wrote blank lines until it reached the length limit.
CHUNK = "[c1] The billing export runs every night at 02:00 and keeps files for 30 days."
ANSWERABLE = f"{CHUNK}\n\nQuestion: How long are billing export files kept?"
UNANSWERABLE = f"{CHUNK}\n\nQuestion: Who is the head of design?"
JUDGE_SYSTEM = """Decide whether the answer agrees with the fact.
Reply with JSON on one line: {"correct": true} or {"correct": false}"""
JUDGE_RIGHT = "Fact: Files are kept for 30 days.\nAnswer: The files are kept for 30 days."
JUDGE_WRONG = "Fact: Files are kept for 30 days.\nAnswer: The files are kept for 90 days."
RERANK = "[1] The office is closed on Sunday.\n\n" + ANSWERABLE.replace("[c1]", "[2]")
EMBED = "How long are billing export files kept?"


class Verdict(BaseModel):
    model_config = ConfigDict(extra="forbid")

    correct: bool


def estimate(models: dict[str, str], prices: dict[str, Price], times: int) -> Decimal:
    """The highest possible cost."""
    answer, judge = prices[models["answer"]], prices[models["judge"]]
    schema = str(Answer.model_json_schema())
    total = Decimal(0)
    for prompt in (ANSWERABLE, UNANSWERABLE):
        total += answer.cost(most_tokens(ANSWER_SYSTEM + prompt + schema), MAX_OUTPUT)
    schema = str(Picks.model_json_schema())
    total += answer.cost(most_tokens(RERANK_SYSTEM + RERANK + schema), MAX_OUTPUT)
    schema = str(Verdict.model_json_schema())
    for prompt in (JUDGE_RIGHT, JUDGE_WRONG):
        total += judge.cost(most_tokens(JUDGE_SYSTEM + prompt + schema), MAX_OUTPUT)
    total *= times
    total += prices[models["embedding"]].cost(most_tokens(EMBED), 0)
    total += prices[NOT_APPROVED].cost(most_tokens(JUDGE_SYSTEM + JUDGE_RIGHT + schema), 1)
    return round_up(total)


def warm_up(
    client: Any,  # noqa: ANN401
    models: dict[str, str],
    prices: dict[str, Price],
    allowance: Allowance,
    times: int,
    say: Callable[[str], None],
) -> bool:
    """Return whether every check passed."""

    def chat(model: str, extra: dict[str, str] | None = None) -> BedrockChatModel:
        return BedrockChatModel(
            model, client=client, price=prices[model], allowance=allowance, extra=extra
        )

    replies: list[ModelReply] = []

    def check(name: str, run: Callable[[], bool]) -> bool:
        replies.clear()
        start = perf_counter()
        try:
            result = "ok" if run() else "WRONG CONTENT"
        except ValidationError:
            result = "WRONG FORMAT"
        except ModelUnavailableError as error:
            result = f"UNAVAILABLE ({error})"
        except ClientError as error:
            result = f"FAILED ({error.response['Error']['Code']})"
        say(f"{name}: {result}, {perf_counter() - start:.1f} s")
        if result.startswith("WRONG"):
            for reply in replies:  # Safe to show: every prompt here is made up.
                say(f"  {reply.output_tokens} of {MAX_OUTPUT} tokens: {reply.text!r}")
        return result == "ok"

    def ask(model: BedrockChatModel, system: str, prompt: str, kind: type[BaseModel]) -> ModelReply:
        reply = model.complete(
            system=system,
            prompt=prompt,
            schema=kind.model_json_schema(),
            max_output_tokens=MAX_OUTPUT,
        )
        replies.append(reply)
        return reply

    answering = chat(models["answer"], {"reasoning_effort": "none"})
    judging = chat(models["judge"])

    def answers() -> bool:
        reply = Answer.model_validate_json(
            ask(answering, ANSWER_SYSTEM, ANSWERABLE, Answer).text, strict=True
        )
        cited = [claim.chunk_ids for claim in reply.claims]
        return reply.answerable and bool(cited) and all(ids == ["c1"] for ids in cited)

    def refuses() -> bool:
        reply = Answer.model_validate_json(
            ask(answering, ANSWER_SYSTEM, UNANSWERABLE, Answer).text, strict=True
        )
        return not reply.answerable and not reply.claims

    def reranks() -> bool:
        reply = ask(answering, RERANK_SYSTEM, RERANK, Picks)
        return Picks.model_validate_json(reply.text).best[:1] == [2]

    def judged(prompt: str) -> bool:
        reply = ask(judging, JUDGE_SYSTEM, prompt, Verdict)
        return Verdict.model_validate_json(reply.text, strict=True).correct

    def embeds() -> bool:
        model = models["embedding"]
        embedder = TitanEmbedder(model, client=client, price=prices[model], allowance=allowance)
        return len(embedder.embed(EMBED)) == 1024

    def is_refused() -> bool:
        try:
            chat(NOT_APPROVED).complete(
                system=JUDGE_SYSTEM,
                prompt=JUDGE_RIGHT,
                schema=Verdict.model_json_schema(),
                max_output_tokens=1,
            )
        except ClientError as error:
            return error.response["Error"]["Code"] == "AccessDeniedException"
        return False

    checks = [
        ("Answer model answers", answers),
        ("Answer model refuses", refuses),
        ("Answer model reranks", reranks),
        ("Judge accepts a right answer", lambda: judged(JUDGE_RIGHT)),
        ("Judge rejects a wrong answer", lambda: not judged(JUDGE_WRONG)),
    ] * times
    checks += [("Embedding model", embeds), ("Unapproved model is blocked", is_refused)]
    return all([check(name, run) for name, run in checks])
