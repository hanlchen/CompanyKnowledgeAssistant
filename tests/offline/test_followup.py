"""Follow-up questions: the rewrite, and that an old answer never outlives the user's access."""

import json
from collections.abc import Sequence
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
import yaml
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

from rag.answer.followup import TURNS, Turn, last_cited, rewrite
from rag.api.app import GONE, Services, create_app
from rag.evals.follow_ups import has_facts, hold, summary
from rag.models.interface import ModelReply, ModelUnavailableError
from rag.models.spending import Price
from rag.search.access import load_users
from rag.search.interface import Chunk
from rag.search.search import fingerprint

LOGIN = LocalLogin()
USERS = load_users(Path(__file__).parents[2] / "config")
TURN = Turn("What does PR 18449 do?", 'It adds the "KMS circuit breaker" for ENG-4824.')


def reply(question: str, standalone: bool = False) -> str:
    return json.dumps({"standalone": standalone, "question": question})


def test_the_first_question_needs_no_model() -> None:
    assert rewrite(ScriptedModel([]), "Who approved it?", []) == "Who approved it?"


def test_a_follow_up_is_rewritten() -> None:
    model = ScriptedModel([reply('Who approved PR 18449, the "KMS circuit breaker"?')])
    new = rewrite(model, "Who approved it?", [TURN])
    assert new == 'Who approved PR 18449, the "KMS circuit breaker"?'
    assert "What does PR 18449 do?" in model.prompts[0]


def test_only_the_last_turns_are_shown() -> None:
    model = ScriptedModel([reply("x", standalone=True)])
    rewrite(model, "x", [Turn(f"question-{n}.", "a") for n in range(TURNS + 1)])
    assert "question-0." not in model.prompts[0] and "question-1." in model.prompts[0]


@pytest.mark.parametrize(
    "bad",
    [
        reply("Who approved PR 18449?", standalone=True),
        reply("Who approved PR 1844?"),  # Part of a number is another number.
        reply("Who approved ENG-4825?"),
        reply('Who approved the "KMS breaker"?'),
        reply("Who approved PR 18449 in 2024?"),
        reply(" "),
        reply("x" * 1001),
        "not json",
        '{"question": "Who?"}',
        ModelUnavailableError("down"),
    ],
)
def test_on_any_doubt_the_question_stays_as_typed(bad: str | Exception) -> None:
    assert rewrite(ScriptedModel([bad]), "Who approved it?", [TURN]) == "Who approved it?"


def test_a_number_may_get_a_hyphen() -> None:
    turn = Turn("What is the discount for 24 months?", "14%.")
    new = "What is the discount for a 12-month contract?"
    assert rewrite(ScriptedModel([reply(new)]), "And for 12 months?", [turn]) == new
    wrong = "What is the discount for a 36-month contract?"
    assert rewrite(ScriptedModel([reply(wrong)]), "And for 12?", [turn]) == "And for 12?"


def test_an_apostrophe_is_not_a_quote() -> None:
    new = "What is the team's plan and the user's role in ENG-4824?"
    assert rewrite(ScriptedModel([reply(new)]), "And the plan?", [TURN]) == new


def doc(name: str, text: str, group: str = "company") -> Chunk:
    return Chunk(f"{name}#0001", name, name, f"{name}\n{text}", "slack", "general", (group,))


SECRET = doc("deal", "The Bluebird price is 900 euros.", "sales")
RULE = doc("rule", "The travel limit is 50 euros.")


class Rewriter:
    """Also stands in for the reranker, whose bad reply only means the search order is kept."""

    def __init__(self) -> None:
        self.next = "x"
        self.prompts: list[str] = []

    def complete(self, *, system: str, prompt: str, **_: Any) -> ModelReply:  # noqa: ANN401
        if "Earlier turns:" not in prompt:
            return ModelReply("{}", 1, 1)
        self.prompts.append(prompt)
        return ModelReply(reply(self.next), 10, 1)


class Chats:
    """The API over documents that can change between two questions."""

    def __init__(self, embedder: HashEmbedder) -> None:
        self.embedder, self.rewriter, self.history = embedder, Rewriter(), MemoryHistory()
        self.limits = MemoryLimits()
        self.documents(SECRET, RULE)

    def documents(self, *chunks: Chunk) -> None:
        index = MemoryIndex(chunks, self.embedder)
        price = Price(Decimal(1), Decimal(1))
        parts = (index, self.embedder.embed, self.rewriter, EverythingModel(), price)
        services = Services(LOGIN, USERS, *parts, self.limits, MemoryAnswers(), self.history)
        self.client = TestClient(create_app(services))

    def headers(self, role: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {LOGIN.issue(role, [role])}"}

    def ask(self, role: str, question: str, conversation: str | None = None) -> Any:  # noqa: ANN401
        body = {"question": question, "conversation_id": conversation}
        return self.client.post("/chat", json=body, headers=self.headers(role))

    def open(self, role: str, conversation: str) -> Any:  # noqa: ANN401
        return self.client.get(f"/conversations/{conversation}", headers=self.headers(role))


@pytest.fixture
def chats(embedder: HashEmbedder) -> Chats:
    return Chats(embedder)


def test_a_conversation(chats: Chats) -> None:
    first = chats.ask("sales", "What is the Bluebird price?").json()
    assert not chats.rewriter.prompts
    chats.rewriter.next = "Who set the Bluebird price?"
    second = chats.ask("sales", "Who set it?", first["conversation_id"]).json()
    assert second["conversation_id"] == first["conversation_id"]
    assert "900 euros" in chats.rewriter.prompts[0]
    turns = chats.history.saved["id-sales", first["conversation_id"]]
    assert [(t.question, t.searched) for t in turns] == [
        ("What is the Bluebird price?", "What is the Bluebird price?"),
        ("Who set it?", "Who set the Bluebird price?"),
    ]
    shown = chats.open("sales", first["conversation_id"]).json()["turns"]
    assert [turn["question"] for turn in shown] == ["What is the Bluebird price?", "Who set it?"]
    assert all(turn["available"] for turn in shown)


def test_nobody_can_use_or_open_another_users_conversation(chats: Chats) -> None:
    conversation = chats.ask("sales", "What is the Bluebird price?").json()["conversation_id"]
    for got in (chats.ask("engineer", "Who?", conversation), chats.open("engineer", conversation)):
        assert got.status_code == 404 and "Bluebird" not in got.text
    missing = "c_" + "0" * 16
    assert chats.ask("sales", "Who?", missing).status_code == 404
    assert chats.open("sales", missing).status_code == 404
    assert chats.ask("sales", "Who?", "c_1#").status_code == 422
    assert chats.client.get(f"/conversations/{conversation}").status_code == 401
    assert not chats.rewriter.prompts


CHANGES: dict[str, Sequence[Chunk]] = {
    "deleted": [RULE],
    "no longer allowed": [replace(SECRET, allowed_groups=("hr",)), RULE],
    "edited": [replace(SECRET, text="deal\nThe Bluebird price is secret."), RULE],
}


@pytest.mark.parametrize("change", CHANGES)
def test_an_answer_is_gone_when_its_document_changed(chats: Chats, change: str) -> None:
    conversation = chats.ask("sales", "What is the Bluebird price?").json()["conversation_id"]
    chats.rewriter.next = "Is 900 euros over the travel limit?"
    chats.ask("sales", "Is that over the travel limit?", conversation)
    chats.documents(*CHANGES[change])
    chats.rewriter.prompts.clear()
    third = chats.ask("sales", "Why?", conversation)
    assert "900" not in third.text and "900" not in "".join(chats.rewriter.prompts)
    shown = chats.open("sales", conversation)
    assert "900" not in shown.text
    turns = shown.json()["turns"]
    assert [turn["answer"] for turn in turns[:2]] == [GONE, GONE]
    assert turns[1]["question"] == "Is that over the travel limit?"  # The user's own words stay.
    assert turns[2]["available"]


def test_a_turn_remembers_the_documents_behind_earlier_turns(chats: Chats) -> None:
    """The second question is searched with a fact from the deal, so it depends on the deal too."""
    chats.documents(SECRET)
    conversation = chats.ask("sales", "What is the Bluebird price?").json()["conversation_id"]
    chats.documents(SECRET, RULE)
    turns = chats.history.saved["id-sales", conversation]
    assert set(turns[0].seen) == {SECRET.key}
    # An older document, still readable, that the second search doesn't find.
    other = doc("other", "Nothing in common.", "sales")
    turns[0] = replace(turns[0], seen={other.key: fingerprint(other)})
    chats.documents(other, *(doc(f"d{n:02}", "euros travel limit") for n in range(30)))
    chats.rewriter.next = "Is 900 euros over the travel limit?"
    chats.ask("sales", "Is that over the limit?", conversation)
    assert turns[1].searched == "Is 900 euros over the travel limit?"
    assert other.key in turns[1].seen and len(turns[1].seen) > 1


def test_the_app_works_without_its_history(chats: Chats) -> None:
    class Down(MemoryHistory):
        def add(self, *_: Any) -> None:  # noqa: ANN401
            raise RuntimeError

    chats.history = Down()
    chats.documents(SECRET, RULE)
    answer = chats.ask("sales", "What is the Bluebird price?")
    assert answer.status_code == 200 and answer.json()["conversation_id"] is None


FIXTURES = Path(__file__).parents[1] / "fixtures"


@pytest.mark.parametrize("file", ["conversations.yaml", "conversations_new.yaml"])
def test_the_test_conversations_are_complete(file: str) -> None:
    conversations = yaml.safe_load((FIXTURES / file).read_text())
    assert len(conversations) == 10
    for conversation in conversations:
        assert conversation["turns"][0]["alone"] and len(conversation["turns"]) >= 3
        for turn in conversation["turns"]:
            assert ("document" in turn) == bool(turn.get("facts"))


@pytest.mark.parametrize(
    ("answer", "facts", "right"),
    [
        ("The limit is 50 MiB.", [["50MiB", "50 MiB"]], True),
        ("The limit is 150 MiB.", [["50 MiB"]], False),
        ("Version 0.8.3 for Go", [["0.8.3"]], True),
        ("Version 10.8.3", [["0.8.3"]], False),
        ("Version 1.0.8.3", [["0.8.3"]], False),
        ("50MB", [["50 MB"]], True),
        ("Pin v2.4.1.", [["2.4.1"]], True),
        ("Pin v12.4.1.", [["2.4.1"]], False),
        ("Set feature.enable_x", [["enable_x"]], True),
        ("It costs $5 per million.", [["$5"]], True),
        ("It costs $5.50.", [["$5"]], False),
        ("Between 12 and 24 months", [["12"], ["24"]], True),
        ("12 months", [["12"], ["24"]], False),
    ],
)
def test_facts_are_matched_as_whole_words(answer: str, facts: Any, right: bool) -> None:  # noqa: ANN401
    assert has_facts(answer, facts) is right


def test_a_test_conversation_is_held_and_marked() -> None:
    turns = [
        {"ask": "What is the limit?", "alone": True, "document": "d", "facts": [["50"]]},
        {"ask": "And there?", "alone": False, "document": "d", "facts": [["7"]]},
        {"ask": "What is the lunch?", "alone": True},
    ]
    asked: list[Any] = []

    def answer(question: dict[str, Any]) -> dict[str, Any]:
        asked.append((question["question"], question["typed"]))
        refused = "nothing found" if "lunch" in question["question"] else None
        read = ["d#0001"]
        return {"question_id": question["question_id"], "refused": refused, "answer": "50"} | {
            "read": read,
            "sources": [{"key": "d#0001"}],
            "usd": 0.0,
        }

    model = ScriptedModel([reply("And the limit there?"), reply("x", standalone=True)])
    price = Price(Decimal(1), Decimal(1))
    rows = hold(
        {"name": "n", "turns": turns},
        answer,
        model,
        price,
        lambda text: ["d"] if "limit" in text else [],
    )
    assert asked[1:] == [("And the limit there?", "And there?"), ("What is the lunch?", None)]
    total = summary(rows)
    assert total["correct"] == total["correct_from_the_right_document"] == [2, 3]
    assert total["correct_follow_ups"] == [0, 1]
    assert total["follow_ups_rewritten"] == [1, 1] and total["standalone_left_as_typed"] == [1, 1]
    assert total["document_found_as_typed"] == [0, 1]
    assert total["document_found_as_searched"] == [1, 1]
    assert total["usd"] > 0


def test_the_last_answers_documents_come_first() -> None:
    turns = [Turn("q", "a", ["d1", "d2"]), Turn("q", "a"), Turn("q", "a", ["d3", "d1"])]
    assert last_cited(turns) == ["d3", "d1", "d2"]


def test_a_follow_up_reads_the_document_of_the_last_answer(chats: Chats) -> None:
    """Its words don't match the document, and 30 others match better."""
    others = [doc(f"d{n:02}", "Who set the travel rule?") for n in range(30)]
    chats.documents(SECRET, *others)
    first = chats.ask("sales", "What is the Bluebird price in euros?").json()
    turns = chats.history.saved["id-sales", first["conversation_id"]]
    turns[0] = replace(turns[0], cited=["deal"])
    chats.rewriter.next = "Who set the travel rule for this?"
    second = chats.ask("sales", "Who set it?", first["conversation_id"]).json()
    assert "900 euros" in second["answer"][0]["text"]
    # A new subject doesn't bring it along.
    chats.rewriter.next = "Who set the travel rule?"
    third = chats.ask("sales", "Who set the travel rule?", first["conversation_id"]).json()
    assert "900 euros" not in third["answer"][0]["text"]
