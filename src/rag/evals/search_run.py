"""Measures the real search index with the development questions."""

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from statistics import median, quantiles
from time import perf_counter
from typing import Any

from rag.evals.search_metrics import report, to_documents
from rag.search.access import Scope
from rag.search.interface import SearchIndex
from rag.search.search import search


def read_questions(file: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in file.read_text().splitlines()]


def run(index: SearchIndex, scope: Scope, questions: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    found, times = [], []
    for question in questions:
        start = perf_counter()
        hits = search(index, scope, text=question["question"])
        times.append(perf_counter() - start)
        found.append(to_documents(hit.chunk.key for hit in hits))
    return report(questions, found) | {
        "seconds": {
            "median": round(median(times), 3),
            "p95": round(quantiles(times, n=20)[-1], 3),
            "slowest": round(max(times), 3),
        }
    }
