import json
from decimal import Decimal
from pathlib import Path

from fakes import HashEmbedder, ScriptedModel

from rag.index.embed import VectorStore
from rag.models.interface import ModelUnavailableError
from rag.models.spending import Price
from rag.search.reword import MOST_BYTES, Reworded, estimate, reword_all, saved, texts

REPLY = json.dumps({"queries": ["idle timeout", "session TTL"], "passage": "Sessions expire."})


def test_saved_questions_are_not_asked_again(tmp_path: Path) -> None:
    file, store = tmp_path / "r.jsonl", VectorStore(tmp_path / "v.sqlite")
    model = ScriptedModel([REPLY, ModelUnavailableError("busy")])
    questions = ["Why was I logged out?", "Who signs?"]
    assert not reword_all(questions, file, model, store, HashEmbedder(), print)
    assert len(saved(file)) == 1
    again = ScriptedModel([REPLY])
    assert reword_all(questions, file, again, store, HashEmbedder(), print)
    assert len(again.prompts) == 1
    assert not store.missing(text for row in saved(file).values() for text in texts(row))


def test_a_bad_reply_is_not_saved(tmp_path: Path) -> None:
    file, store = tmp_path / "r.jsonl", VectorStore(tmp_path / "v.sqlite")
    model = ScriptedModel(['{"queries": ["cut o'])
    assert not reword_all(["x"], file, model, store, HashEmbedder(), print)
    assert saved(file) == {}


def test_texts_are_limited_and_the_passage_is_last() -> None:
    row = Reworded(queries=["a", " ", "b" * 2000, "d"], passage="p")
    assert texts(row) == ["a", "b" * MOST_BYTES, "p"]


def test_estimate() -> None:
    price = Price(Decimal("0.15"), Decimal("0.65"))
    one = estimate(["x"], price, price)
    assert 0 < one < estimate(["x"] * 9, price, price)
