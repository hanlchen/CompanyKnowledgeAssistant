import json
from decimal import Decimal
from pathlib import Path

from fakes import HashEmbedder, ScriptedModel

from rag.index.embed import VectorStore
from rag.models.interface import ModelUnavailableError
from rag.models.spending import Price
from rag.search.reword import estimate, reword_all, saved


def test_saved_questions_are_not_asked_again(tmp_path: Path) -> None:
    file, store = tmp_path / "r.jsonl", VectorStore(tmp_path / "v.sqlite")
    model = ScriptedModel([json.dumps({"query": "idle timeout"}), ModelUnavailableError("busy")])
    questions = ["Why was I logged out?", "Who signs?"]
    assert not reword_all(questions[:1] + ["Who signs?"], file, model, store, HashEmbedder(), print)
    assert len(saved(file)) == 1
    again = ScriptedModel([json.dumps({"query": "approver"})])
    assert reword_all(questions, file, again, store, HashEmbedder(), print)
    assert len(again.prompts) == 1
    assert set(saved(file).values()) == {"idle timeout", "approver"}
    assert not store.missing(saved(file).values())


def test_a_bad_reply_is_not_saved(tmp_path: Path) -> None:
    file, store = tmp_path / "r.jsonl", VectorStore(tmp_path / "v.sqlite")
    model = ScriptedModel(['{"query": "cut o'])
    assert not reword_all(["x"], file, model, store, HashEmbedder(), print)
    assert saved(file) == {}


def test_estimate() -> None:
    price = Price(Decimal("0.15"), Decimal("0.65"))
    one = estimate(["x"], price, price)
    assert 0 < one < estimate(["x"] * 9, price, price)
