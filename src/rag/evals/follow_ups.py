"""Runs the test conversations. The facts are exact names and numbers, so code can mark them."""

import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from rag.answer.followup import Turn, last_cited, rewrite
from rag.models.interface import ChatModel
from rag.models.meter import Meter
from rag.models.spending import Price

Row = dict[str, Any]


def has_facts(answer: str, facts: Sequence[Sequence[str]]) -> bool:
    """Every fact, in one of its spellings, not as a part of a longer word or number.

    A space in a spelling is optional: 50 MB is 50MB. A version may start with v.
    """

    def pattern(spelling: str) -> str:
        words = r"\s?".join(map(re.escape, spelling.split()))
        return rf"(?:(?<!\w)|(?<=\bv))(?<!\d\.){words}(?!\w|\.\d)"

    return all(
        any(re.search(pattern(spelling), answer, re.IGNORECASE) for spelling in fact)
        for fact in facts
    )


def hold(
    conversation: Mapping[str, Any],
    answer: Callable[[dict[str, Any]], Row],
    rewriter: ChatModel,
    price: Price,
    documents_found: Callable[[str], Sequence[str]],
) -> list[Row]:
    """One conversation, turn by turn. The chatbot's own answers are the history."""
    history: list[Turn] = []
    rows = []
    for number, turn in enumerate(conversation["turns"], start=1):
        typed, meter = turn["ask"], Meter(rewriter, price)
        searched = rewrite(meter, typed, history)
        rewritten = searched != typed
        question = {
            "question_id": f"{conversation['name']}, turn {number}",
            "question": searched,
            "typed": typed if rewritten else None,
            "earlier": last_cited(history) if rewritten else (),
        }
        row = answer(question)
        if right := turn.get("document"):
            read = {key.rpartition("#")[0] for key in row["read"]}
            correct = row["refused"] is None and has_facts(row["answer"], turn["facts"])
            finds = {
                "document_read": right in read,
                "found_as_typed": right in documents_found(typed),
                "found_as_searched": right in documents_found(searched),
            }
        else:
            correct, finds = row["refused"] is not None, {}
        cited = {source["key"].rpartition("#")[0] for source in row["sources"]}
        proven = correct and (right is None or right in cited)
        rows.append(
            row
            | finds
            | {
                "typed": typed,
                "searched": searched,
                "alone": turn["alone"],
                "correct": correct,
                "proven": proven,
            }
            | {"usd": row["usd"] + float(meter.cost)}
        )
        if "error" not in row:
            history.append(Turn(searched, row["answer"], sorted(cited)))
    return rows


def summary(rows: Sequence[Row]) -> dict[str, Any]:
    later = [row for row in rows if not row["question_id"].endswith("turn 1")]
    dependent = [row for row in later if not row["alone"]]
    known = [row for row in dependent if "document_read" in row]

    def count(chosen: Sequence[Row], field: str) -> list[int]:
        return [sum(bool(row[field]) for row in chosen), len(chosen)]

    return {
        "turns": len(rows),
        "errors": sum("error" in row for row in rows),
        "correct": count(rows, "correct"),
        "correct_from_the_right_document": count(rows, "proven"),
        "correct_follow_ups": count(dependent, "correct"),
        "follow_ups_from_the_right_document": count(dependent, "proven"),
        "follow_ups_rewritten": [
            sum(row["searched"] != row["typed"] for row in dependent),
            len(dependent),
        ],
        "standalone_left_as_typed": [
            sum(row["searched"] == row["typed"] for row in later if row["alone"]),
            len(later) - len(dependent),
        ],
        "document_found_as_typed": count(known, "found_as_typed"),
        "document_found_as_searched": count(known, "found_as_searched"),
        "usd": round(sum(row["usd"] for row in rows), 6),
    }
