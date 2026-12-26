"""Answers questions, scores the saved answers, and writes both down for a person to read.

Answering and scoring are separate, so that Han can mark the answers before any score exists.
"""

import json
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from statistics import mean, median
from typing import Any

import numpy as np

from rag.answer.format import Answer
from rag.answer.graph import CALLS, Result, build
from rag.answer.prompt import MAX_OUTPUT, SYSTEM, write_prompt
from rag.evals import judge
from rag.models.bedrock import likely_tokens, most_tokens
from rag.models.interface import ChatModel, ModelUnavailableError
from rag.models.meter import Meter
from rag.models.spending import Price, SpendingError, round_up
from rag.search.access import Scope
from rag.search.interface import Chunk, SearchHit, SearchIndex
from rag.search.rerank import best_of_each, most_cost, usable

AT_ONCE = 4
Row = dict[str, Any]


def most_answer_cost(
    question: str, hits: Sequence[SearchHit], longest_chunk: Chunk, limit: int, price: Price
) -> Decimal:
    """The highest possible cost of one question. The reranker decides which chunks are read, so
    this counts every one as the longest chunk there is."""
    longest = [longest_chunk] * limit
    text = SYSTEM + write_prompt(question, longest) + json.dumps(Answer.model_json_schema())
    # 100 more for the block marks and the note on a second try.
    one = price.cost(most_tokens(text) + 100 * (len(longest) + 1), MAX_OUTPUT)
    return most_cost(question, hits, price) + CALLS * one


def answer_one(
    question: Mapping[str, Any],
    index: SearchIndex,
    scope: Scope,
    embed: Callable[[str], Sequence[float]],
    reranker: ChatModel,
    model: ChatModel,
    price: Price,
    limit: int,
    keyword_only: bool = False,
) -> Row:
    ranking, answering = Meter(reranker, price), Meter(model, price)
    graph = build(index, scope, embed, ranking, answering, limit, keyword_only)
    row: Row = {"question_id": question["question_id"]}
    try:
        state = graph.invoke(
            {"question": question["question"], "typed": question.get("typed")}
            | {"earlier": question.get("earlier", ())}
        )
    except (ModelUnavailableError, SpendingError) as error:
        row["error"] = str(error)
        state = {}
    result: Result = state.get("result", Result())
    seconds = {step: round(value, 2) for step, value in state.get("seconds", {}).items()}
    return row | {
        "refused": result.refused,
        "answer": result.text,
        "statements": [
            {"text": s.text, "citations": list(s.citations), "conflict": s.conflict}
            for s in result.statements
        ],
        "sources": [{"key": c.key, "title": c.title, "source": c.source} for c in result.sources],
        "read": [hit.chunk.key for hit in state.get("hits", [])],
        "answer_calls": state.get("calls", 0),
        "reranked": any(usable(reply.text) for reply in ranking.replies),
        "seconds": seconds | {"total": round(sum(seconds.values()), 2)},
        "tokens": [
            sum(reply.input_tokens for reply in answering.replies),
            sum(reply.output_tokens for reply in answering.replies),
        ],
        "usd": float(ranking.cost + answering.cost),
    }


def answer_all(questions: Sequence[Mapping[str, Any]], one: Callable[[Any], Row]) -> list[Row]:
    with ThreadPoolExecutor(AT_ONCE) as pool:
        return list(pool.map(one, questions))


def likely_answer_cost(
    question: str, hits: Sequence[SearchHit], longest_chunk: Chunk, limit: int, price: Price
) -> Decimal:
    """The limit for one question in a run: about twice what it really costs."""
    shown = SYSTEM + write_prompt(question, [longest_chunk] * limit)
    shown += json.dumps(Answer.model_json_schema())
    ranked = "".join(hit.chunk.text for hit in best_of_each(hits))
    return price.cost(likely_tokens(shown) + likely_tokens(ranked), MAX_OUTPUT)


def _prompts(
    question: Mapping[str, Any], row: Row, texts: Mapping[str, str]
) -> tuple[str, list[str], str | None]:
    answer = row["answer"]
    cited = [source["key"] for source in row["sources"]]
    claims = [(s["text"], [texts[cited[n - 1]] for n in s["citations"]]) for s in row["statements"]]
    return (
        judge.correct_prompt(question["question"], question["gold_answer"], answer),
        [judge.fact_prompt(answer, fact) for fact in question["answer_facts"]],
        judge.faithful_prompt(claims) if claims else None,
    )


def likely_judge_cost(
    questions: Sequence[Mapping[str, Any]],
    rows: Sequence[Row],
    texts: Mapping[str, str],
    price: Price,
) -> Decimal:
    """About twice what it really costs. A verdict is about 15 tokens long, and a reason 50."""
    total = Decimal(0)
    for question, row in zip(questions, rows, strict=True):
        correct, facts, faithful = _prompts(question, row, texts)
        for prompt in [correct, *facts, *([faithful] if faithful else [])]:
            total += price.cost(likely_tokens(prompt), 100)
    return round_up(total)


def score_one(
    question: Mapping[str, Any], row: Row, texts: Mapping[str, str], model: ChatModel
) -> Row:
    correct, facts, faithful = _prompts(question, row, texts)
    is_correct, reason = judge.judge_correct(model, correct)
    present = [judge.judge_fact(model, prompt) for prompt in facts]
    supported = None
    if faithful is not None:
        supported = judge.judge_faithful(model, faithful, len(row["statements"]))
    judged = is_correct is not None and None not in present
    complete = mean(map(bool, present)) if present else 1.0
    cited = {source["key"].rpartition("#")[0] for source in row["sources"]}
    read = {key.rpartition("#")[0] for key in row["read"]}
    expected = set(question["expected_doc_ids"])
    return {
        "question_id": row["question_id"],
        "judged": judged and (faithful is None or supported is not None),
        "correct": is_correct,
        "reason": reason,
        "facts": present,
        "complete": complete,
        "score": complete if is_correct else 0.0,
        "supported": supported,
        "document_recall": len(cited & expected) / len(expected) if expected else None,
        "documents_read": len(read & expected) / len(expected) if expected else None,
        "extra_documents": len(cited - expected) if expected else None,
    }


def _average(values: Sequence[Any]) -> float | None:
    known = [float(value) for value in values if value is not None]
    return round(mean(known), 4) if known else None


def summary(
    questions: Sequence[Mapping[str, Any]], rows: Sequence[Row], scores: Sequence[Row]
) -> Row:
    """High-level questions are left out of the headline score and shown beside it."""
    kinds = [question["question_type"] for question in questions]
    main = [s for s, kind in zip(scores, kinds, strict=True) if kind != "high_level"]
    missing = [r for r, kind in zip(rows, kinds, strict=True) if kind == "info_not_found"]
    others = [r for r, kind in zip(rows, kinds, strict=True) if kind != "info_not_found"]
    claims = [value for score in scores for value in score["supported"] or []]
    total = [row["seconds"]["total"] for row in rows]
    wrong = [
        score["correct"] is False and not row["refused"] and "error" not in row
        for score, row in zip(scores, rows, strict=True)
    ]
    by_type: dict[str, list[int]] = {}
    for score, kind in zip(scores, kinds, strict=True):
        right, count = by_type.get(kind, [0, 0])
        by_type[kind] = [right + bool(score["correct"]), count + 1]
    return {
        "questions": len(rows),
        "all_correct": _average([s["correct"] for s in scores]),
        "confidently_wrong": _average(wrong),
        "headline": _average([s["score"] for s in main]),
        "headline_with_high_level": _average([s["score"] for s in scores]),
        "correct": _average([s["correct"] for s in main]),
        "complete": _average([s["complete"] for s in main]),
        "faithful": _average(claims),
        "document_recall": _average([s["document_recall"] for s in scores]),
        "documents_read": _average([s["documents_read"] for s in scores]),
        "extra_documents": _average([s["extra_documents"] for s in scores]),
        "not_found_refused": [sum(bool(r["refused"]) for r in missing), len(missing)],
        "wrong_refusals": [sum(bool(r["refused"]) for r in others), len(others)],
        "correct_by_type": by_type,
        "errors": sum("error" in row for row in rows),
        "not_judged": sum(not score["judged"] for score in scores),
        "seconds": {
            "median": round(median(total), 2),
            "p95": round(float(np.percentile(total, 95)), 2),
        },
        "usd_per_question": round(mean(row["usd"] for row in rows), 6),
    }


def sheet(
    questions: Sequence[Mapping[str, Any]],
    rows: Sequence[Row],
    scores: Sequence[Row] | None = None,
) -> str:
    """Question, expected answer, our answer and sources, side by side. Scores only if given."""
    lines = []
    for number, (question, row) in enumerate(zip(questions, rows, strict=True), start=1):
        lines += [f"## {number}. {question['question']}", ""]
        lines += [f"`{row['question_id']}` · {question['question_type']}", ""]
        lines += [f"**Expected answer:** {question['gold_answer']}", "", "**Chatbot:**", ""]
        for s in row["statements"]:
            marks = "".join(f"[{n}]" for n in s["citations"])
            lines.append(f"- {s['text']} {marks}{' (documents disagree)' * s['conflict']}")
        if not row["statements"]:
            lines.append(f"- {row.get('error', row['answer'])}")
        lines.append("")
        for n, source in enumerate(row["sources"], start=1):
            doc_id = source["key"].rpartition("#")[0]
            right = " ✓" if doc_id in question["expected_doc_ids"] else ""
            title = source["title"].replace("|", "/")
            lines.append(f"{n}. {source['source']}: {title} (`{source['key']}`){right}")
        lines += ["", f"{row['seconds']['total']} s, ${row['usd']:.4f}", ""]
        if scores is not None:
            score = scores[number - 1]
            held = score["supported"]
            lines += [
                f"**Judge:** {'correct' if score['correct'] else 'not correct'}. "
                f"{score['reason']} Facts: {sum(map(bool, score['facts']))} of "
                f"{len(score['facts'])}. "
                f"Claims supported: {'-' if held is None else f'{sum(held)} of {len(held)}'}.",
                "",
            ]
    return "\n".join(lines)


def save(file: Path, content: Any) -> None:  # noqa: ANN401
    file.parent.mkdir(parents=True, exist_ok=True)
    text = content if isinstance(content, str) else json.dumps(content, indent=1)
    file.write_text(text.rstrip() + "\n")
