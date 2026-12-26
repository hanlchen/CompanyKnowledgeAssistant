"""The final test with the 400 held-back questions.

Nobody may see single questions or their results before the scores are final. Those stay in a
folder that Git ignores. Only totals are printed or saved in results/.
"""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

QUESTIONS = Path("data/eval/test_400.jsonl")
PRIVATE = Path("data/eval/final")
NAME = "final"


def totals(result: Mapping[str, Any]) -> dict[str, Any]:
    """A search report without the results of single questions."""
    return {key: value for key, value in result.items() if not key.endswith("_by_question")}


def unanswered(
    questions: Sequence[dict[str, Any]], rows: Sequence[Mapping[str, Any]]
) -> list[dict[str, Any]]:
    """The questions that never got an answer because of an error. Others are never asked again."""
    done = {row["question_id"] for row in rows if "error" not in row}
    return [question for question in questions if question["question_id"] not in done]


def merge(
    questions: Sequence[Mapping[str, Any]],
    old: Sequence[dict[str, Any]],
    new: Sequence[dict[str, Any]],
) -> list[dict[str, Any]]:
    rows = {row["question_id"]: row for row in [*old, *new]}
    return [rows[question["question_id"]] for question in questions]
