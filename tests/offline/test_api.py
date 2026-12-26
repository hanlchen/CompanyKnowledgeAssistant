"""The API with fake AWS parts: who gets in, what they get, and what a refusal looks like."""

import json
import logging
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any

import jwt
import pytest
from fakes import (
    EverythingModel,
    HashEmbedder,
    LocalLogin,
    MemoryIndex,
    MemoryLimits,
    ScriptedModel,
)
from fastapi.testclient import TestClient

from rag.answer.graph import REFUSAL
from rag.api.app import Services, create_app
from rag.api.limits import LimitError, MinuteLimit
from rag.api.login import User, cognito
from rag.evals.scope import evaluation_scope
from rag.models.interface import ModelUnavailableError
from rag.models.spending import Price, SpendingError
from rag.search.access import load_users, user_scope
from rag.search.interface import Chunk

USERS = load_users(Path(__file__).parents[2] / "config")
ROLES = ("engineer", "sales")
FIXTURES = json.loads((Path(__file__).parents[1] / "fixtures" / "documents.json").read_text())
CHUNKS = [Chunk(**row | {"allowed_groups": tuple(row["allowed_groups"])}) for row in FIXTURES]
SCOPES = {role: user_scope(User("x", role, role), USERS) for role in ROLES}
BARRED = [(role, c) for role in ROLES for c in CHUNKS if not SCOPES[role].allows(c)]
NOT_FOUND = '{"answerable": false, "claims": []}'
LOGIN = LocalLogin()


@pytest.fixture
def services(index: MemoryIndex, embedder: HashEmbedder) -> Services:
    model = EverythingModel()
    price = Price(Decimal(1), Decimal(1))
    return Services(LOGIN, USERS, index, embedder.embed, model, model, price, MemoryLimits())


@pytest.fixture
def client(services: Services) -> TestClient:
    return TestClient(create_app(services))


def ask(client: TestClient, role: str, question: str, /, **extra: Any) -> Any:  # noqa: ANN401
    token = LOGIN.issue(role, [role])
    return client.post(
        "/chat",
        json={"question": question} | extra,
        headers={"Authorization": f"Bearer {token}"},
    )


def body_of(chunk: Chunk) -> str:
    return chunk.text.partition("\n")[2]


@pytest.mark.parametrize(
    ("role", "chunk"), BARRED, ids=[f"{role}-{chunk.key[:6]}" for role, chunk in BARRED]
)
def test_a_barred_document_never_comes_out(client: TestClient, role: str, chunk: Chunk) -> None:
    """Ask with the document's own words. The fake model repeats everything it is shown."""
    reply = ask(client, role, chunk.text[:1000])
    assert reply.status_code == 200
    shown = "\n".join(part["text"] for part in reply.json()["answer"])
    shown += "\n".join(source["title"] + source["excerpt"] for source in reply.json()["sources"])
    assert chunk.title not in shown
    assert body_of(chunk)[:40] not in shown
    titles = {c.title for c in CHUNKS if SCOPES[role].allows(c)}
    assert {source["title"] for source in reply.json()["sources"]} <= titles


@pytest.mark.parametrize("role", ROLES)
def test_an_allowed_document_does_come_out(services: Services, role: str) -> None:
    """Without this, the tests above could pass because nothing ever comes out."""
    for chunk in CHUNKS:
        if SCOPES[role].allows(chunk):
            client = TestClient(create_app(services))  # A new one, for a new minute limit.
            reply = ask(client, role, chunk.text[:1000]).json()
            assert body_of(chunk)[:40] in reply["answer"][0]["text"]
            assert chunk.title in {source["title"] for source in reply["sources"]}


def test_there_are_enough_leak_tests() -> None:
    assert len(BARRED) >= 18
    assert {c.key[:3] for _, c in BARRED} == {"eng", "sal", "own", "hid"}


@pytest.mark.parametrize(
    "extra", [{"role": "engineer"}, {"groups": ["engineering"]}, {"user": "engineer"}]
)
def test_a_role_in_the_request_is_refused(client: TestClient, extra: dict[str, Any]) -> None:
    assert ask(client, "sales", "router restart", **extra).status_code == 422


def test_a_role_in_a_header_or_address_changes_nothing(client: TestClient) -> None:
    token = LOGIN.issue("sales", ["sales"])
    reply = client.post(
        "/chat?role=engineer",
        json={"question": "router restart runbook"},
        headers={"Authorization": f"Bearer {token}", "X-Role": "engineer"},
    )
    assert "Runbook" not in reply.text


@pytest.mark.parametrize(
    ("token", "status", "code"),
    [
        (None, 401, "sign_in_required"),
        ("", 401, "sign_in_required"),
        ("not-a-token", 401, "sign_in_required"),
        (LocalLogin().issue("engineer", ["engineer"]), 401, "sign_in_required"),
        (LOGIN.issue("engineer", ["engineer"], exp=int(time.time()) - 60), 401, "sign_in_required"),
        (LOGIN.issue("engineer", ["engineer"], aud="other"), 401, "sign_in_required"),
        (LOGIN.issue("engineer", ["engineer"], token_use="access"), 401, "sign_in_required"),  # noqa: S106
        (LOGIN.issue("engineer", []), 403, "no_access"),
        (LOGIN.issue("engineer", ["engineer", "sales"]), 403, "no_access"),
        (LOGIN.issue("sales", ["engineer"]), 403, "no_access"),
        (LOGIN.issue("stranger", ["engineer"]), 403, "no_access"),
    ],
    ids=[
        *("missing", "empty", "garbage", "forged", "expired", "other app", "wrong type"),
        *("no role", "two roles", "role of another", "unknown person"),
    ],
)
def test_bad_tokens(client: TestClient, token: str | None, status: int, code: str) -> None:
    headers = {} if token is None else {"Authorization": f"Bearer {token}"}
    reply = client.post("/chat", json={"question": "router"}, headers=headers)
    assert (reply.status_code, reply.json()["error"]) == (status, code)
    assert set(reply.json()) == {"error", "trace_id"}


def test_an_edited_token_is_refused(client: TestClient) -> None:
    head, _, sign = LOGIN.issue("sales", ["sales"]).split(".")
    claims = jwt.decode(LOGIN.issue("engineer", ["engineer"]), options={"verify_signature": False})
    payload = jwt.encode(claims, "x" * 32, algorithm="HS256").split(".")[1]
    headers = {"Authorization": f"Bearer {head}.{payload}.{sign}"}
    assert client.post("/chat", json={"question": "x"}, headers=headers).status_code == 401


def test_the_login_service_being_down_is_not_a_bad_token(services: Services) -> None:
    """Uses the real Cognito code. The offline tests block its network call."""

    class Down:
        def verify(self, token: str) -> User:
            raise jwt.PyJWKClientConnectionError("down")

    app = create_app(replace(services, login=Down()))
    assert ask(TestClient(app), "sales", "x").status_code == 503
    assert cognito("https://login.test/pool", "client") is not None


@pytest.mark.parametrize("question", ["", "   ", "x" * 1001, None, 5, ["x"]])
def test_bad_questions(client: TestClient, question: Any) -> None:  # noqa: ANN401
    reply = ask(client, "sales", question)
    assert (reply.status_code, reply.json()["error"]) == (422, "invalid_request")


def test_a_huge_request_is_refused_before_it_is_read(client: TestClient) -> None:
    assert client.post("/chat", content=b"x" * 20_000).status_code == 422
    assert client.post("/chat", content=iter([b"x"])).status_code == 422  # No length given.


def test_every_refusal_looks_the_same(services: Services, embedder: HashEmbedder) -> None:
    def refusal(changed: Services) -> dict[str, Any]:
        reply = ask(TestClient(create_app(changed)), "sales", "the secret budget cut")
        assert reply.status_code == 200
        return {k: v for k, v in reply.json().items() if k != "trace_id"}

    bad = json.dumps(
        {"answerable": True, "claims": [{"text": "x", "chunk_ids": ["c99"], "conflict": False}]}
    )
    nothing = refusal(replace(services, index=MemoryIndex([], embedder)))
    not_there = refusal(replace(services, model=ScriptedModel([NOT_FOUND])))
    uncited = refusal(replace(services, model=ScriptedModel([bad, bad])))
    assert nothing == not_there == uncited
    assert nothing["answer"][0]["text"] == REFUSAL and nothing["sources"] == []


def test_limits(services: Services) -> None:
    client = TestClient(create_app(replace(services, limits=MemoryLimits(2))))
    assert [ask(client, "sales", "x").status_code for _ in range(3)] == [200, 200, 429]
    client = TestClient(create_app(services))
    assert [ask(client, "sales", "x").status_code for _ in range(11)][-2:] == [200, 429]
    assert ask(client, "engineer", "x").status_code == 200  # Each user has their own limit.


def test_the_minute_limit_ends() -> None:
    now = [0.0]
    limit = MinuteLimit(1, lambda: now[0])
    limit.take("a")
    with pytest.raises(LimitError):
        limit.take("a")
    now[0] = 60.0
    limit.take("a")


def test_failures_give_no_details(services: Services, caplog: pytest.LogCaptureFixture) -> None:
    secret = "secret-from-a-document"  # noqa: S105

    def broken(error: Exception) -> Callable[[str], list[float]]:
        def embed(_: str) -> list[float]:
            raise error

        return embed

    for error, status in [
        (ModelUnavailableError(secret), 503),
        (RuntimeError(secret), 503),
        (SpendingError(secret), 429),
    ]:
        limits = MemoryLimits()
        app = create_app(replace(services, embed=broken(error), limits=limits))
        with caplog.at_level(logging.DEBUG, "rag"):
            reply = ask(TestClient(app), "sales", secret)
        assert reply.status_code == status
        assert secret not in reply.text and secret not in caplog.text
        assert limits.spent == []  # The amount set aside is kept.


def test_a_slow_question_is_stopped(services: Services) -> None:
    def slow(_: str) -> list[float]:
        time.sleep(0.3)
        return [0.0] * 256

    app = create_app(replace(services, embed=slow), seconds=0.05)
    assert ask(TestClient(app), "sales", "x").status_code == 503


def test_logs_hold_no_questions_answers_or_titles(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.DEBUG, "rag"):
        reply = ask(client, "sales", "Bluebird pilot pricing").json()
    ours = "\n".join(r.getMessage() for r in caplog.records if r.name.startswith("rag"))
    assert reply["trace_id"] in ours
    for text in ("Bluebird", "Pilot pricing", LOGIN.issue("sales", ["sales"])[:20]):
        assert text not in ours


def test_two_users_at_once_never_see_each_others_data(client: TestClient) -> None:
    def one(n: int) -> None:
        role = ROLES[n % 2]
        reply = ask(client, role, "Bluebird router restart review schedule commission")
        titles = {source["title"] for source in reply.json()["sources"]}
        allowed = {c.title for c in CHUNKS if SCOPES[role].allows(c)}
        assert titles and titles <= allowed
        assert any(c.title in titles for c in CHUNKS if c.allowed_groups != ("company",))

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(one, range(20)))


def test_health_and_unknown_pages(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
    for path in ("/docs", "/openapi.json", "/conversations/c_1"):
        assert client.get(path).json()["error"] == "not_found"


def test_the_evaluation_account_cannot_start_on_aws(monkeypatch: pytest.MonkeyPatch) -> None:
    assert "evaluation" in evaluation_scope(USERS).groups
    monkeypatch.setenv("ECS_CONTAINER_METADATA_URI_V4", "http://169.254.170.2/v4/x")
    with pytest.raises(RuntimeError):
        evaluation_scope(USERS)
