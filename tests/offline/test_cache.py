"""The cache must never give an answer from a text that changed or that the user can't see."""

import json
from collections.abc import Sequence
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from fakes import (
    EverythingModel,
    HashEmbedder,
    LocalLogin,
    MemoryAnswers,
    MemoryHistory,
    MemoryIndex,
    MemoryLimits,
    ScriptedModel,
)
from fastapi.testclient import TestClient

from rag.api.app import Services, create_app
from rag.api.cache import CachedModel, is_an_answer
from rag.models.interface import ModelReply
from rag.models.spending import Price
from rag.search.access import load_users
from rag.search.interface import Chunk
from rag.search.rerank import usable

LOGIN = LocalLogin()
USERS = load_users(Path(__file__).parents[2] / "config")
ASK = {"system": "s", "prompt": "p", "schema": {}, "max_output_tokens": 5}
GOOD = json.dumps(
    {"answerable": True, "claims": [{"text": "x", "chunk_ids": ["c1"], "conflict": False}]}
)


class Counting(EverythingModel):
    def __init__(self) -> None:
        self.calls = 0

    def complete(self, **options: Any) -> ModelReply:  # noqa: ANN401
        self.calls += 1
        return super().complete(**options)


class App:
    """One API whose documents can be replaced, with one cache."""

    def __init__(self, embedder: HashEmbedder) -> None:
        self.model, self.replies, self.embedder = Counting(), dict[str, str](), embedder

    def ask(self, documents: Sequence[Chunk], role: str, question: str) -> dict[str, Any]:
        model = CachedModel(self.model, "m", Memory(self.replies), is_an_answer)
        ranker = ScriptedModel(['{"best": []}'])
        price = Price(Decimal(1), Decimal(1))
        index = MemoryIndex(documents, self.embedder)
        embed = self.embedder.embed
        parts = (
            index,
            embed,
            ranker,
            model,
            price,
            MemoryLimits(),
            MemoryAnswers(),
            MemoryHistory(),
        )
        client = TestClient(create_app(Services(LOGIN, USERS, *parts)))
        headers = {"Authorization": f"Bearer {LOGIN.issue(role, [role])}"}
        reply = client.post("/chat", json={"question": question}, headers=headers)
        assert reply.status_code == 200
        return {k: v for k, v in reply.json().items() if k not in ("trace_id", "conversation_id")}


class Memory:
    def __init__(self, saved: dict[str, str]) -> None:
        self._saved = saved

    def get(self, key: str) -> str | None:
        return self._saved.get(key)

    def put(self, key: str, text: str) -> None:
        self._saved[key] = text


def doc(name: str, text: str, group: str = "company") -> Chunk:
    return Chunk(f"{name}#0001", name, name, f"{name}\n{text}", "slack", "general", (group,))


RULE, OTHER = doc("rule", "The travel limit is 50 euros."), doc("food", "Lunch is at noon.")


@pytest.fixture
def app(embedder: HashEmbedder) -> App:
    return App(embedder)


def test_the_same_question_is_answered_once(app: App) -> None:
    first = app.ask([RULE, OTHER], "sales", "What is the travel limit?")
    again = app.ask([RULE, OTHER], "sales", "  What is the  travel limit? ")
    assert first == again and app.model.calls == 1


def test_two_people_share_an_answer_only_from_the_same_documents(app: App) -> None:
    app.ask([RULE, OTHER], "sales", "What is the travel limit?")
    app.ask([RULE, OTHER], "engineer", "What is the travel limit?")
    assert app.model.calls == 1
    secret = doc("deal", "The travel limit for the secret deal is 900 euros.", "sales")
    seen = app.ask([RULE, OTHER, secret], "sales", "What is the travel limit?")
    assert "900" in json.dumps(seen)
    assert "900" not in json.dumps(
        app.ask([RULE, OTHER, secret], "engineer", "What is the travel limit?")
    )


def test_any_change_to_a_document_drops_the_answer(app: App) -> None:
    question = "What is the travel limit?"
    assert "50 euros" in json.dumps(app.ask([RULE, OTHER], "sales", question))
    edited = doc("rule", "The travel limit is 80 euros.")
    changed = json.dumps(app.ask([edited, OTHER], "sales", question))
    assert "80 euros" in changed and "50 euros" not in changed
    assert "50 euros" not in json.dumps(app.ask([OTHER], "sales", question))  # Deleted.
    barred = replace(RULE, allowed_groups=("engineering",))
    assert "50 euros" not in json.dumps(app.ask([barred, OTHER], "sales", question))
    newer = doc("new", "The new travel limit is 70 euros.")
    assert "70 euros" in json.dumps(app.ask([RULE, OTHER, newer], "sales", question))
    moved = replace(RULE, updated_at=1_800_000_000)
    calls = app.model.calls
    app.ask([moved, OTHER], "sales", question)
    assert app.model.calls == calls + 1  # A new date can change which document wins.


@pytest.mark.parametrize("bad", ["not json", '{"answerable": false, "claims": []}', "{}"])
def test_refusals_and_broken_replies_are_not_kept(bad: str) -> None:
    model = CachedModel(ScriptedModel([bad, GOOD]), "m", Memory({}), is_an_answer)
    assert model.complete(**ASK).text == bad
    assert model.complete(**ASK).text == GOOD
    saved = model.complete(**ASK)
    assert (saved.text, saved.input_tokens, saved.output_tokens) == (GOOD, 0, 0)
    assert usable('{"best": [1]}') and not usable('{"best": [1')


def test_another_model_or_rule_does_not_share() -> None:
    saved: dict[str, str] = {}
    CachedModel(ScriptedModel([GOOD]), "a", Memory(saved), is_an_answer).complete(**ASK)
    fresh = ScriptedModel([GOOD] * 2)
    CachedModel(fresh, "b", Memory(saved), is_an_answer).complete(**ASK)
    CachedModel(fresh, "a", Memory(saved), is_an_answer).complete(**ASK | {"system": "new rules"})
    assert len(fresh.prompts) == 2


def test_a_broken_cache_does_not_stop_the_app() -> None:
    class Down:
        def get(self, key: str) -> str | None:
            raise RuntimeError

        def put(self, key: str, text: str) -> None:
            raise RuntimeError

    assert (
        CachedModel(ScriptedModel([GOOD]), "m", Down(), is_an_answer).complete(**ASK).text == GOOD
    )
