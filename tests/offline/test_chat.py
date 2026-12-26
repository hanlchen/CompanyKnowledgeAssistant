"""The chat window, with a made-up signed-in user and the real API behind it."""

import re
import time
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
import streamlit
from fakes import (
    EverythingModel,
    HashEmbedder,
    LocalLogin,
    MemoryAnswers,
    MemoryHistory,
    MemoryIndex,
    MemoryLimits,
)
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from rag.api.app import Services, create_app
from rag.models.spending import Price
from rag.search.access import load_users

ROOT = Path(__file__).parents[2]
CHAT = ROOT / "src" / "rag" / "chat" / "app.py"
LOGIN = LocalLogin()


class SignedIn(dict[str, Any]):
    """Like st.user after signing in."""

    is_logged_in = True

    def __init__(self, role: str, seconds: int = 3600) -> None:
        ends = int(time.time()) + seconds
        super().__init__({"sub": f"id-{role}", "cognito:username": role, "exp": ends})
        self.tokens = {"id": LOGIN.issue(role, [role], exp=ends)}


@pytest.fixture
def out(monkeypatch: pytest.MonkeyPatch, index: MemoryIndex, embedder: HashEmbedder) -> list[str]:
    model, price = EverythingModel(), Price(Decimal(1), Decimal(1))
    users = load_users(ROOT / "config")
    api = TestClient(
        create_app(
            Services(
                LOGIN,
                users,
                index,
                embedder.embed,
                model,
                model,
                price,
                MemoryLimits(),
                MemoryAnswers(),
                MemoryHistory(),
            )
        )
    )

    def post(url: str, **options: Any) -> httpx.Response:  # noqa: ANN401
        options.pop("timeout")
        return api.post(url.removeprefix("http://localhost:8000"), **options)

    signed_out: list[str] = []
    monkeypatch.setattr(httpx, "post", post)
    monkeypatch.setattr(streamlit, "logout", lambda: signed_out.append("out"))
    return signed_out


def texts(page: AppTest) -> str:
    return "\n".join(str(element.value) for element in page.text)


def test_a_stranger_sees_only_the_sign_in_button(
    monkeypatch: pytest.MonkeyPatch, out: list[str]
) -> None:
    monkeypatch.setattr(streamlit, "user", SimpleNamespace(is_logged_in=False))
    page = AppTest.from_file(str(CHAT)).run()
    assert not page.exception
    assert [button.label for button in page.button] == ["Sign in"]
    assert not page.chat_input


def test_ask_a_question(monkeypatch: pytest.MonkeyPatch, out: list[str]) -> None:
    monkeypatch.setattr(streamlit, "user", SignedIn("sales"))
    page = AppTest.from_file(str(CHAT)).run()
    page.chat_input[0].set_value("Bluebird pilot pricing").run()
    assert not page.exception and not page.error
    assert "Pilot pricing" in texts(page)
    assert "Router restart incident" not in texts(page)
    assert LOGIN.issue("sales", ["sales"])[:30] not in texts(page)
    page.run()
    assert "Pilot pricing" in texts(page)  # Earlier turns stay on the screen.


def test_two_people_in_one_browser_never_share_turns(
    monkeypatch: pytest.MonkeyPatch, out: list[str]
) -> None:
    monkeypatch.setattr(streamlit, "user", SignedIn("sales"))
    page = AppTest.from_file(str(CHAT)).run()
    page.chat_input[0].set_value("Bluebird pilot pricing").run()
    other = AppTest.from_file(str(CHAT)).run()
    assert "Bluebird" not in texts(other)
    monkeypatch.setattr(streamlit, "user", SignedIn("engineer"))
    page.run()
    assert "Bluebird" not in texts(page)


def test_an_expired_token_signs_the_user_out(
    monkeypatch: pytest.MonkeyPatch, out: list[str]
) -> None:
    monkeypatch.setattr(streamlit, "user", SignedIn("sales", seconds=-60))
    page = AppTest.from_file(str(CHAT)).run()
    assert out == ["out"] and not page.chat_input


def test_a_token_the_api_refuses_signs_the_user_out(
    monkeypatch: pytest.MonkeyPatch, out: list[str]
) -> None:
    user = SignedIn("sales")
    user.tokens = {"id": LocalLogin().issue("sales", ["sales"])}
    monkeypatch.setattr(streamlit, "user", user)
    page = AppTest.from_file(str(CHAT)).run()
    page.chat_input[0].set_value("Bluebird").run()
    assert out == ["out"] and "turns" not in page.session_state


def test_the_chat_can_only_reach_the_api() -> None:
    code = CHAT.read_text()
    assert not re.search(r"cache_data|cache_resource", code), "Shared between users"
    assert not re.search(r"boto|^from rag|^import rag", code, re.MULTILINE), "Only the API may"
    assert not re.search(r"st\.(markdown|write|html)|unsafe", code), "Would show a document's code"
    config = (ROOT / ".streamlit" / "config.toml").read_text()
    assert 'showErrorDetails = "none"' in config and "gatherUsageStats = false" in config


def test_thumbs(monkeypatch: pytest.MonkeyPatch, out: list[str]) -> None:
    """Click the thumbs the way Streamlit does: set the value, then call back."""
    sent: list[Any] = []
    real = httpx.post

    def post(url: str, **options: Any) -> httpx.Response:  # noqa: ANN401
        reply = real(url, **options)
        if url.endswith("/feedback"):
            sent.append((options["json"]["helpful"], reply.status_code))
        return reply

    def thumbs(kind: str, *, key: str, on_change: Any, args: Any) -> None:  # noqa: ANN401
        assert kind == "thumbs"
        for value in (1, 0, None):
            streamlit.session_state[key] = value
            on_change(*args)

    monkeypatch.setattr(httpx, "post", post)
    monkeypatch.setattr(streamlit, "feedback", thumbs)
    monkeypatch.setattr(streamlit, "user", SignedIn("sales"))
    page = AppTest.from_file(str(CHAT)).run()
    page.chat_input[0].set_value("Bluebird pilot pricing").run()
    assert not page.exception
    assert sent[:3] == [(True, 204), (False, 204), (None, 204)]


def test_follow_ups_stay_in_one_conversation(
    monkeypatch: pytest.MonkeyPatch, out: list[str]
) -> None:
    sent: list[Any] = []
    real = httpx.post

    def post(url: str, **options: Any) -> httpx.Response:  # noqa: ANN401
        reply = real(url, **options)
        sent.append((options["json"]["conversation_id"], reply.json().get("conversation_id")))
        return reply

    monkeypatch.setattr(httpx, "post", post)
    monkeypatch.setattr(streamlit, "user", SignedIn("sales"))
    page = AppTest.from_file(str(CHAT)).run()
    page.chat_input[0].set_value("Bluebird pilot pricing").run()
    page.chat_input[0].set_value("Who set it?").run()
    next(b for b in page.button if b.label == "New conversation").click().run()
    assert "Bluebird" not in texts(page)
    page.chat_input[0].set_value("Router restart").run()
    assert not page.exception
    assert sent[0][0] is None and sent[1] == (sent[0][1], sent[0][1])
    assert sent[2][0] is None and sent[2][1] != sent[0][1]
