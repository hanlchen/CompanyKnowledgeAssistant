"""Splits the benchmark questions into starter, development and test sets."""

import random
from collections import defaultdict
from collections.abc import Mapping, Sequence
from typing import Any

Question = dict[str, Any]


def split(
    questions: Sequence[Question],
    *,
    starter: Mapping[str, int],
    development_share: float,
    seed: int,
) -> tuple[list[Question], list[Question], list[Question]]:
    """Return starter, development (which includes the starter) and test questions."""
    by_type: dict[str, list[Question]] = defaultdict(list)
    for question in sorted(questions, key=lambda q: q["question_id"]):
        by_type[question["question_type"]].append(question)
    if unknown := set(starter) - set(by_type):
        raise ValueError(f"Unknown question types: {unknown}")
    first: list[Question] = []
    development: list[Question] = []
    test: list[Question] = []
    for name, group in sorted(by_type.items()):
        random.Random(f"{seed}:questions:{name}").shuffle(group)  # noqa: S311
        size = round(len(group) * development_share)
        if starter.get(name, 0) > size:
            raise ValueError(f"The starter set needs more {name} questions than development has")
        first += group[: starter.get(name, 0)]
        development += group[:size]
        test += group[size:]
    return first, development, test


def mark(question: Question, hidden_answers: set[str]) -> Question:
    """Record which answer documents aren't loaded. Such questions are scored separately."""
    missing = [d for d in question["expected_doc_ids"] if d in hidden_answers]
    return question | {"hidden_doc_ids": missing, "scorable": not missing}
