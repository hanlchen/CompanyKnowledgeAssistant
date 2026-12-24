"""Rewords a question with the terms a document would probably use, as a second search."""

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

MAX_OUTPUT = 150
MOST_BYTES = 1000
"""The most of a reworded question that is embedded."""
SYSTEM = """Write one search query for the documents of a company that runs AI models for customers:
chat threads, email, tickets, wiki pages, pull requests, call notes and customer records.
The question may avoid the words the document uses. Replace its descriptions with the technical
terms, short forms and jargon the document's author most likely wrote. Keep every name, number, date
and ID. Don't answer the question, and don't invent names, numbers or IDs.
Example: "setting that logs people out when they walk away" becomes
"idle session timeout, automatic logout, session TTL".
Reply with JSON on one line: {"query": "..."}"""


class Reworded(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str


def reword(model: ChatModel, question: str) -> str:
    """The model sees only the question. Raises ValidationError if the reply doesn't fit."""
    reply = model.complete(
        system=SYSTEM,
        prompt=f"Question: {question}",
        schema=Reworded.model_json_schema(),
        max_output_tokens=MAX_OUTPUT,
    )
    query = Reworded.model_validate_json(reply.text).query.strip()
    return query.encode()[:MOST_BYTES].decode(errors="ignore")


def saved(file: Path) -> dict[str, str]:
    if not file.exists():
        return {}
    rows = [json.loads(line) for line in file.read_text().splitlines()]
    return {row["question"]: row["query"] for row in rows}


def estimate(questions: Sequence[str], chat: Price, embedding: Price) -> Decimal:
    """The highest possible cost."""
    schema = json.dumps(Reworded.model_json_schema())
    total = Decimal(0)
    for question in questions:
        total += chat.cost(most_tokens(f"{SYSTEM}Question: {question}{schema}"), MAX_OUTPUT)
        total += embedding.cost(MOST_BYTES + most_tokens(""), 0)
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
                query = reword(model, question)
                with lock, file.open("a") as out:
                    times.append(perf_counter() - start)
                    out.write(json.dumps({"question": question, "query": query}) + "\n")
                    done[question] = query
            for query in store.missing([done[question]]):
                store.save(query, embedder.embed(query))
        except (ModelUnavailableError, ValidationError) as error:
            say(f"Failed: {type(error).__name__}")
            return False
        return True

    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(one, questions))
    if times:
        say(f"Reworded {len(times)}. Median {median(times):.2f} s, slowest {max(times):.2f} s.")
    return all(results)
