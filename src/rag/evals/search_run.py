"""Measures the real search index with the development questions."""

import json
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from statistics import mean, median, quantiles
from time import perf_counter
from typing import Any, Literal

from rag.data.chunk import tokens
from rag.evals.search_metrics import report, to_documents
from rag.search.access import Scope
from rag.search.interface import SearchHit, SearchIndex
from rag.search.rerank import Reranker, keep, rerank
from rag.search.search import search

Kind = Literal["keyword", "vector", "hybrid"]
KEPT = (8, 12, 16)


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
    reranker: Reranker | None = None,
) -> dict[str, Any]:
    """The search times don't include embedding the question, which is done before."""
    if kind != "keyword" and embed is None:
        raise ValueError("Search by meaning needs an embedder")
    results: list[list[SearchHit]] = []
    search_times, rerank_times = [], []
    for question in questions:
        text = question["question"]
        vector = embed(text) if embed is not None and kind != "keyword" else None
        start = perf_counter()
        hits = search(index, scope, text=None if kind == "vector" else text, vector=vector)
        search_times.append(perf_counter() - start)
        if reranker is not None:
            start = perf_counter()
            hits = rerank(reranker, text, hits)
            rerank_times.append(perf_counter() - start)
        results.append(hits)
    found = [to_documents(hit.chunk.key for hit in hits) for hits in results]
    return report(questions, found) | {
        "kept_chunks": {str(limit): kept(questions, results, limit) for limit in KEPT},
        "search_seconds": seconds(search_times),
        "rerank_seconds": seconds(rerank_times) if rerank_times else None,
    }
