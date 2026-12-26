import json
from typing import Any

from rag.stats import read_log, show, summary, warnings


def answered(**changes: Any) -> dict[str, Any]:  # noqa: ANN401
    return {
        "time": "2026-12-26T10:00:00.000+00:00",
        "event": "answered",
        "refused": None,
        "reranked": True,
        "answer_calls": 1,
        "usd": 0.003,
        "seconds": {"search": 0.1, "rerank": 0.7, "read": 0.1, "answer": 1.1, "total": 2.0},
    } | changes


def rated(answer: str, helpful: bool | None) -> dict[str, Any]:
    return {"event": "rated", "answer": answer, "helpful": helpful}


def test_the_numbers() -> None:
    rows = [
        answered(),
        answered(refused="not in the documents", answer_calls=2, time="2026-12-27T01:00:00"),
        answered(reranked=False, cached=True),
        {"event": "request failed"},
        {"event": "request refused", "code": "limit_reached"},
        *(rated("a", True), rated("a", False), rated("b", True), rated("c", True)),
        rated("c", None),
    ]
    log = [json.dumps(row) for row in rows] + ["not json", "5", "{}"]
    total = summary(read_log(log))
    assert (total["answered"], total["refused"], total["failed"]) == (3, 1, 1)
    assert (total["reranking_failed"], total["asked_twice"], total["limit_reached"]) == (1, 1, 1)
    assert total["cached"] == 1
    assert (total["helpful"], total["not_helpful"]) == (1, 1)  # Only the last rating counts.
    assert total["dollars"] == 0.009 and total["dollars_per_question"] == 0.003
    assert total["dollars_by_day"] == {"2026-12-26": 0.006, "2026-12-27": 0.003}
    assert total["seconds"]["total"] == {"median": 2.0, "p95": 2.0}
    assert "No warnings." in show(total)


def test_an_empty_log() -> None:
    assert "Questions answered: 0" in show(summary([]))


def test_warnings() -> None:
    slow = answered(seconds={"total": 20.0}, usd=0.5, refused="x")
    rows = [slow] * 20 + [{"event": "request failed"}] * 5
    rows += [rated(str(n), False) for n in range(20)]
    assert len(warnings(summary(rows))) == 5
    alert = {"event": "SECURITY: the search filter let through x"}
    assert "access filter" in warnings(summary([alert]))[0]
