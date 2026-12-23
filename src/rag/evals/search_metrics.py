"""Recall@10 and MRR@10, counted in documents."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass


def to_documents(keys: Iterable[str]) -> list[str]:
    """Chunk keys, best first, to documents. A document gets the place of its best chunk."""
    return list(dict.fromkeys(key.rpartition("#")[0] for key in keys))


def recall(found: Sequence[str], expected: Sequence[str], at: int = 10) -> float:
    """The share of expected documents in the first `at` results."""
    return len(set(expected) & set(found[:at])) / len(set(expected))


def reciprocal_rank(found: Sequence[str], expected: Sequence[str], at: int = 10) -> float:
    """1 if the first result is expected, 1/2 if the second is the first expected one, and so on."""
    for place, doc_id in enumerate(found[:at], start=1):
        if doc_id in expected:
            return 1 / place
    return 0.0


def first_place(found: Sequence[str], expected: Sequence[str]) -> int | None:
    """Where the first expected document is, counting from 1. None if it wasn't found."""
    return next((n for n, doc_id in enumerate(found, start=1) if doc_id in expected), None)


@dataclass(frozen=True)
class Score:
    questions: int
    recall: float
    mrr: float
    top_1: float = 0.0
    """The share of questions whose first expected document is in place 1. Same for the others."""
    top_3: float = 0.0
    top_5: float = 0.0
    top_10: float = 0.0


def average(pairs: Sequence[tuple[Sequence[str], Sequence[str]]]) -> Score:
    """Score (found, expected) pairs. Questions without an expected document don't count."""
    scored = [(found, expected) for found, expected in pairs if expected]
    if not scored:
        return Score(0, 0.0, 0.0)
    places = [first_place(*pair) for pair in scored]

    def within(top: int) -> float:
        return sum(place is not None and place <= top for place in places) / len(scored)

    return Score(
        len(scored),
        sum(recall(*pair) for pair in scored) / len(scored),
        sum(reciprocal_rank(*pair) for pair in scored) / len(scored),
        *map(within, (1, 3, 5, 10)),
    )
