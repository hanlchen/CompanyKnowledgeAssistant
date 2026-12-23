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


@dataclass(frozen=True)
class Score:
    questions: int
    recall: float
    mrr: float


def average(pairs: Sequence[tuple[Sequence[str], Sequence[str]]]) -> Score:
    """Score (found, expected) pairs. Questions without an expected document don't count."""
    scored = [(found, expected) for found, expected in pairs if expected]
    if not scored:
        return Score(0, 0.0, 0.0)
    return Score(
        len(scored),
        sum(recall(*pair) for pair in scored) / len(scored),
        sum(reciprocal_rank(*pair) for pair in scored) / len(scored),
    )
