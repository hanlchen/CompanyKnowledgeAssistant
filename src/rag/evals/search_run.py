"""Measures the real search index with the development questions."""

import json
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from statistics import mean, median, quantiles
from time import perf_counter
from typing import Any, Literal

from rag.data.chunk import tokens
from rag.evals.search_metrics import report, to_documents
from rag.models.interface import ChatModel
from rag.search.access import Scope
from rag.search.interface import SearchHit, SearchIndex
from rag.search.rerank import rerank
from rag.search.search import hybrid, keep, search

Kind = Literal["keyword", "vector", "hybrid-equal", "hybrid", "hybrid-reranked"]
"""hybrid-equal is AWS's own merge. hybrid is ours. The chatbot uses hybrid-reranked."""
SIZES = (8, 12, 16, 24)


def read_questions(file: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in file.read_text().splitlines()]


def seconds(times: Sequence[float]) -> dict[str, float]:
    return {
        "median": round(median(times), 3),
        "p95": round(quantiles(times, n=20)[-1], 3),
        "slowest": round(max(times), 3),
    }


def kept(
    questions: Sequence[Mapping[str, Any]], results: Sequence[Sequence[SearchHit]], limit: int
) -> dict[str, float]:
    """How many right documents are left in the chunks the answer model would read."""
    shares, sizes = [], []
    for question, hits in zip(questions, results, strict=True):
        chosen = keep(hits, limit)
        sizes.append(sum(tokens(hit.chunk.text) for hit in chosen))
        if expected := set(question["expected_doc_ids"]):
            shares.append(len(expected & {hit.chunk.doc_id for hit in chosen}) / len(expected))
    return {"right_documents": mean(shares), "estimated_tokens": round(mean(sizes))}


def run(
    index: SearchIndex,
    scope: Scope,
    questions: Sequence[Mapping[str, Any]],
    kind: Kind = "keyword",
    embed: Callable[[str], Sequence[float]] | None = None,
    model: ChatModel | None = None,
) -> dict[str, Any]:
    """The search times don't include embedding the question, which is done before."""
    if (kind == "hybrid-reranked") != (model is not None):
        raise ValueError("Only hybrid-reranked needs a model")
    if kind != "keyword" and embed is None:
        raise ValueError("Search by meaning needs an embedder")
    results: list[list[SearchHit]] = []
    times = []
    for question in questions:
        text = question["question"]
        vector = embed(text) if embed is not None and kind != "keyword" else None
        start = perf_counter()
        if kind in ("hybrid", "hybrid-reranked") and vector is not None:
            hits = hybrid(index, scope, text, vector)
            if model is not None:
                hits = rerank(model, text, hits)
        else:
            hits = search(index, scope, text=None if kind == "vector" else text, vector=vector)
        times.append(perf_counter() - start)
        results.append(hits)
    found = [to_documents(hit.chunk.key for hit in hits) for hits in results]
    return report(questions, found) | {
        "kept_chunks": {str(limit): kept(questions, results, limit) for limit in SIZES},
        "search_seconds": seconds(times),
    }
