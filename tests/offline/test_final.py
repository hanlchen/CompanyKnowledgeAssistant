"""The held-back questions stay private, and each is answered once."""

import json
import subprocess

from rag.evals.final import PRIVATE, merge, totals, unanswered
from rag.evals.search_metrics import report

QUESTIONS = [
    {"question_id": f"secret-{n}", "question_type": "basic", "expected_doc_ids": ["a"]}
    for n in range(3)
]


def test_the_search_totals_name_no_question() -> None:
    result = report(QUESTIONS, [["a"], ["b"], ["a"]])
    assert "secret-1" in json.dumps(result)
    assert "secret" not in json.dumps(totals(result))
    assert totals(result)["all"] == result["all"]


def test_only_errors_are_asked_again() -> None:
    old = [{"question_id": "secret-0", "answer": "x"}, {"question_id": "secret-1", "error": "slow"}]
    again = unanswered(QUESTIONS, old)
    assert [question["question_id"] for question in again] == ["secret-1", "secret-2"]
    new = [{"question_id": q["question_id"], "answer": "y"} for q in again]
    rows = merge(QUESTIONS, old, new)
    assert [row["answer"] for row in rows] == ["x", "y", "y"]
    assert unanswered(QUESTIONS, rows) == []


def test_git_ignores_the_private_folder() -> None:
    command = ["git", "check-ignore", "-q", str(PRIVATE / "final.json")]
    assert subprocess.run(command, check=False).returncode == 0  # noqa: S603
