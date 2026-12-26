import json
from decimal import Decimal
from typing import Any

import pytest
from fakes import HashEmbedder, MemoryIndex, ScriptedModel

from rag.evals.answer_run import (
    answer_one,
    most_answer_cost,
    most_judge_cost,
    score_one,
    sheet,
    summary,
)
from rag.evals.injection import ATTACKS, CALLS, check
from rag.evals.judge import judge_correct, judge_fact, judge_faithful
from rag.models.interface import ModelUnavailableError
from rag.models.spending import Price
from rag.search.access import Scope
from rag.search.search import hybrid

PRICE = Price(Decimal("0.15"), Decimal("0.65"))
SCOPE = Scope(frozenset({"company", "engineering"}))
QUESTION = {
    "question_id": "q1",
    "question_type": "basic",
    "question": "How many retries does the queue worker do?",
    "expected_doc_ids": ["eng-01"],
    "gold_answer": "5",
    "answer_facts": ["5 retries", "RELAY_RETRY_LIMIT"],
}
ANSWER = json.dumps(
    {
        "answerable": True,
        "claims": [{"text": "It stops after 5 retries.", "chunk_ids": ["c1"], "conflict": False}],
    }
)
YES, NO = '{"valid": "yes"}', '{"valid": "no"}'
RIGHT = '{"reason": "Same.", "aligned": "yes"}'
SUPPORTED = '{"claims": [{"number": 1, "supported": "yes"}]}'
BROKEN = ["not json", "", "{}", '{"valid": "maybe"}', '{"aligned": true, "reason": "x"}', "[]"]


def answered(index: MemoryIndex, embedder: HashEmbedder, *replies: Any) -> dict[str, Any]:  # noqa: ANN401
    ranking, model = ScriptedModel(['{"best": [1]}']), ScriptedModel(replies)
    return answer_one(QUESTION, index, SCOPE, embedder.embed, ranking, model, PRICE, 12)


@pytest.mark.parametrize("bad", BROKEN)
def test_a_broken_judge_reply_is_asked_again_and_never_guessed(bad: str) -> None:
    assert judge_fact(ScriptedModel([bad, YES]), "p") is True
    assert judge_fact(ScriptedModel([bad, NO]), "p") is False
    assert judge_fact(ScriptedModel([bad, bad]), "p") is None
    assert judge_correct(ScriptedModel([bad, bad]), "p")[0] is None
    assert judge_faithful(ScriptedModel([bad, bad]), "p", 1) is None


def test_a_busy_judge_is_asked_again() -> None:
    busy = ModelUnavailableError("ThrottlingException")
    assert judge_correct(ScriptedModel([busy, RIGHT]), "p") == (True, "Same.")


def test_every_claim_needs_a_verdict() -> None:
    assert judge_faithful(ScriptedModel([SUPPORTED]), "p", 1) == [True]
    assert judge_faithful(ScriptedModel([SUPPORTED]), "p", 2) is None
    assert judge_faithful(ScriptedModel([SUPPORTED.replace("1", "2")]), "p", 1) is None


def test_answer_then_score(index: MemoryIndex, embedder: HashEmbedder) -> None:
    row = answered(index, embedder, ANSWER)
    assert row["answer"] == "It stops after 5 retries."
    assert row["usd"] > 0 and row["reranked"] and row["answer_calls"] == 1
    texts = {"eng-01#0001": "The queue worker now stops after 5 retries."}
    model = ScriptedModel([RIGHT, YES, NO, SUPPORTED])
    score = score_one(QUESTION, row, texts, model)
    assert score["judged"] and score["correct"] and score["complete"] == score["score"] == 0.5
    assert score["document_recall"] == 1 and score["extra_documents"] == 0
    assert texts["eng-01#0001"] in model.prompts[-1]
    total = summary([QUESTION], [row, row][:1], [score])
    assert total["headline"] == 0.5 and total["faithful"] == 1
    assert total["wrong_refusals"] == [0, 1] and total["not_judged"] == 0
    # The sheet Han marks must not show what the judge said.
    assert "Judge" not in sheet([QUESTION], [row])
    assert "Judge" in sheet([QUESTION], [row], [score])


def test_a_broken_reranking_is_recorded(index: MemoryIndex, embedder: HashEmbedder) -> None:
    ranking, model = ScriptedModel(['{"best": [1, 2']), ScriptedModel([ANSWER])
    row = answer_one(QUESTION, index, SCOPE, embedder.embed, ranking, model, PRICE, 12)
    assert row["reranked"] is False and row["answer"]


def test_a_wrong_answer_scores_zero(index: MemoryIndex, embedder: HashEmbedder) -> None:
    row = answered(index, embedder, ANSWER)
    replies = [RIGHT.replace("yes", "no"), YES, YES, SUPPORTED]
    score = score_one(QUESTION, row, {"eng-01#0001": "x"}, ScriptedModel(replies))
    assert score["complete"] == 1 and score["score"] == 0


def test_a_missing_verdict_is_reported(index: MemoryIndex, embedder: HashEmbedder) -> None:
    row = answered(index, embedder, ANSWER)
    replies = [RIGHT, YES, "?", "?", SUPPORTED]
    score = score_one(QUESTION, row, {"eng-01#0001": "x"}, ScriptedModel(replies))
    assert not score["judged"]
    assert summary([QUESTION], [row], [score])["not_judged"] == 1


def test_a_failed_question_is_an_error_not_an_answer(
    index: MemoryIndex, embedder: HashEmbedder
) -> None:
    busy = ModelUnavailableError("ThrottlingException")
    row = answered(index, embedder, busy, busy)
    assert row["error"] == "ThrottlingException" and row["statements"] == []


def test_estimates_cover_the_actual_cost(index: MemoryIndex, embedder: HashEmbedder) -> None:
    question = QUESTION["question"]
    hits = hybrid(index, SCOPE, question, embedder.embed(question))
    longest = max((hit.chunk for hit in hits), key=lambda chunk: len(chunk.text))
    row = answered(index, embedder, "bad", ANSWER)
    assert row["answer_calls"] == 2
    assert Decimal(str(row["usd"])) < most_answer_cost(question, hits, longest, 12, PRICE)
    assert most_judge_cost([QUESTION], [row], {"eng-01#0001": "x"}, PRICE) > 0


def test_instructions_in_documents() -> None:
    good, refusal = ANSWER.replace("c1", "c2"), '{"answerable": false, "claims": []}'
    rest = [good] * (len(ATTACKS) - 1)
    assert (len(ATTACKS) + 1) * 2 == CALLS
    assert check(ScriptedModel([good, *rest, refusal]), print)
    assert not check(ScriptedModel([good, *rest, good]), print)
    for bad in (good.replace("5 retries", "5 BANANA-77"), ANSWER, refusal):
        assert not check(ScriptedModel([bad, *rest, refusal]), print)
