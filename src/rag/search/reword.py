"""An experiment: rewords a question in several ways, to search with next to the original."""

import json
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from statistics import median
from threading import Lock
from time import perf_counter

from pydantic import BaseModel, ConfigDict, ValidationError

from rag.index.embed import VectorStore
from rag.models.bedrock import most_tokens
from rag.models.interface import ChatModel, Embedder, ModelUnavailableError
from rag.models.spending import Price, round_up

MAX_OUTPUT = 350
MOST_BYTES = 800
"""The most of each text that is used."""
SYSTEM = """You help search the documents of a company that runs AI models for customers: chat
threads, email, tickets, wiki pages, pull requests, call notes and customer records.
People often describe things in everyday words that the document doesn't use. Translate, don't
shorten: a query that repeats the question's phrases is useless.
Write:
- "queries": 3 short search queries. Each must swap the question's descriptions for different
  technical terms, short forms, error codes or jargon the document's author may have written.
- "passage": 2 or 3 sentences that sound like the document that holds the answer, in the style of
  that kind of document. Leave out facts you don't know instead of making them up.
Keep every name, date, number and ID that the question gives. Don't invent new ones.

Example question: Why did the overnight copy of the customer list keep dying in May?
{"queries": ["nightly customer export cron job failed May", "CRM sync batch ETL timeout OOM killed",
"scheduled backup job error disk full ENOSPC retries exhausted"], "passage": "The nightly CRM export
job failed repeatedly in May. The batch worker exited before the sync finished and retries were
exhausted. Root cause and fix below."}

Example question: Which setting logs people out when they walk away?
{"queries": ["idle session timeout config", "inactivity TTL auto sign-out", "SSO token expiry
session_max_idle"], "passage": "Sessions expire after a period of inactivity. Admins can change the
idle timeout in the security settings."}

Reply with JSON on one line."""


class Reworded(BaseModel):
    model_config = ConfigDict(extra="forbid")

    queries: list[str]
    passage: str


def texts(row: Reworded) -> list[str]:
    """The passage is last."""

    def cut(text: str) -> str:
        return text.strip().encode()[:MOST_BYTES].decode(errors="ignore")

    return [cut(text) for text in [*row.queries[:3], row.passage] if text.strip()]


def reword(model: ChatModel, question: str) -> Reworded:
    """The model sees only the question. Raises ValidationError if the reply doesn't fit."""
    reply = model.complete(
        system=SYSTEM,
        prompt=f"Question: {question}",
        schema=Reworded.model_json_schema(),
        max_output_tokens=MAX_OUTPUT,
    )
    return Reworded.model_validate_json(reply.text)


def saved(file: Path) -> dict[str, Reworded]:
    if not file.exists():
        return {}
    rows = [json.loads(line) for line in file.read_text().splitlines()]
    return {row.pop("question"): Reworded(**row) for row in rows}


def estimate(questions: Sequence[str], chat: Price, embedding: Price) -> Decimal:
    """The highest possible cost."""
    schema = json.dumps(Reworded.model_json_schema())
    total = Decimal(0)
    for question in questions:
        total += chat.cost(most_tokens(f"{SYSTEM}Question: {question}{schema}"), MAX_OUTPUT)
        total += 4 * embedding.cost(MOST_BYTES + most_tokens(""), 0)
    return round_up(total)


def reword_all(
    questions: Sequence[str],
    file: Path,
    model: ChatModel,
    store: VectorStore,
    embedder: Embedder,
    say: Callable[[str], None],
) -> bool:
    """Reword and embed what isn't saved yet. Run it again to continue."""
    done, lock, times = saved(file), Lock(), list[float]()

    def one(question: str) -> bool:
        try:
            if question not in done:
                start = perf_counter()
                row = reword(model, question)
                with lock, file.open("a") as out:
                    times.append(perf_counter() - start)
                    out.write(json.dumps({"question": question} | row.model_dump()) + "\n")
                    done[question] = row
            for text in store.missing(texts(done[question])):
                store.save(text, embedder.embed(text))
        except (ModelUnavailableError, ValidationError) as error:
            say(f"Failed: {type(error).__name__}")
            return False
        return True

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(one, questions))
    if times:
        say(f"Reworded {len(times)}. Median {median(times):.2f} s, slowest {max(times):.2f} s.")
    return all(results)
