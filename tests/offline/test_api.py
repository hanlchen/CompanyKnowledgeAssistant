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
    MemoryAnswers,
    MemoryHistory,
    MemoryIndex,
    MemoryLimits,
    ScriptedModel,
)
from fastapi.testclient import TestClient

from rag.answer.graph import REFUSAL
from rag.api.app import AT_ONCE, Services, create_app
from rag.api.login import User, cognito
from rag.evals.scope import evaluation_scope
from rag.logs import JsonLines, trace
from rag.models.interface import ModelUnavailableError
from rag.models.spending import Price, SpendingError
from rag.search.access import load_users, user_scope
from rag.search.interface import Chunk, SearchHit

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
    return Services(
        LOGIN,
        USERS,
        index,
        embedder.embed,
        model,
        model,
        price,
        MemoryLimits(),
        MemoryAnswers(),
        MemoryHistory(),
    )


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
        return {k: v for k, v in reply.json().items() if k not in ("trace_id", "conversation_id")}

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


def lines(caplog: pytest.LogCaptureFixture) -> list[dict[str, Any]]:
    return [json.loads(JsonLines().format(r)) for r in caplog.records if r.name.startswith("rag")]


def test_logs_hold_no_questions_answers_or_titles(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.DEBUG, "rag"):
        ask(client, "sales", "Bluebird pilot pricing")
    ours = json.dumps(lines(caplog))
    for text in ("Bluebird", "Pilot pricing", LOGIN.issue("sales", ["sales"])[:20]):
        assert text not in ours


def test_an_answer_is_logged_with_its_speed_and_cost(
    services: Services, caplog: pytest.LogCaptureFixture
) -> None:
    app = create_app(services)
    with caplog.at_level(logging.INFO, "rag"):
        reply = ask(TestClient(app), "sales", "Bluebird pilot pricing").json()
    line = next(line for line in lines(caplog) if line["event"] == "answered")
    assert set(line["seconds"]) == {"search", "rerank", "read", "answer", "total"}
    assert line["usd"] > 0 and line["input_tokens"] == 200 and line["answer_calls"] == 1
    saved = services.answers.saved["id-sales", reply["trace_id"]]  # type: ignore[attr-defined]
    assert saved["cited"] and saved["usd"] > 0 and saved["seconds"] > 0
    assert "Bluebird" not in str(saved)


def test_every_line_about_a_question_has_its_trace_id(
    services: Services, caplog: pytest.LogCaptureFixture
) -> None:
    """Also those written by the two search threads and by the reranker."""

    class Broken:
        def query(self, **_: Any) -> list[SearchHit]:  # noqa: ANN401
            return [SearchHit(chunk, 1.0) for chunk in CHUNKS]

    app = create_app(replace(services, index=Broken()))
    with caplog.at_level(logging.INFO, "rag"):
        # As in a server, where the formatter runs in the thread that logs.
        stamp = logging.Filter()
        stamp.filter = lambda r: setattr(r, "seen", trace.get()) or True  # type: ignore[method-assign]
        caplog.handler.addFilter(stamp)
        reply = ask(TestClient(app), "sales", "x").json()
        caplog.handler.removeFilter(stamp)
    ours = [r for r in caplog.records if r.name.startswith("rag")]
    names = {r.name for r in ours}
    assert {"rag.search.search", "rag.search.rerank", "rag.api"} <= names
    assert {r.seen for r in ours} == {reply["trace_id"]}  # type: ignore[attr-defined]


def rate(client: TestClient, role: str, trace_id: Any, helpful: Any) -> int:  # noqa: ANN401
    token = LOGIN.issue(role, [role])
    body = {"trace_id": trace_id, "helpful": helpful}
    headers = {"Authorization": f"Bearer {token}"}
    return client.post("/feedback", json=body, headers=headers).status_code


def test_rating_an_answer(services: Services, caplog: pytest.LogCaptureFixture) -> None:
    client = TestClient(create_app(services))
    trace_id = ask(client, "sales", "Bluebird").json()["trace_id"]
    saved = services.answers.saved["id-sales", trace_id]  # type: ignore[attr-defined]
    with caplog.at_level(logging.INFO, "rag"):
        for helpful in (True, False, None):
            assert rate(client, "sales", trace_id, helpful) == 204
            assert saved["helpful"] is helpful
    rated = [line for line in lines(caplog) if line["event"] == "rated"]
    assert [line["helpful"] for line in rated] == [True, False, None]
    assert {line["answer"] for line in rated} == {trace_id}


def test_nobody_can_rate_another_users_answer(client: TestClient) -> None:
    trace_id = ask(client, "sales", "Bluebird").json()["trace_id"]
    assert rate(client, "engineer", trace_id, True) == 404
    assert rate(client, "sales", "t_" + "0" * 16, True) == 404
    assert client.post("/feedback", json={"trace_id": trace_id, "helpful": True}).status_code == 401
    for bad in ("x", None, "t_" + "0" * 16 + "#"):
        assert rate(client, "sales", bad, True) == 422
    assert rate(client, "sales", trace_id, "yes") == 422


def test_an_answer_is_shown_even_if_it_cannot_be_saved(services: Services) -> None:
    class Down(MemoryAnswers):
        def save(self, *_: Any) -> None:  # noqa: ANN401
            raise RuntimeError

    app = create_app(replace(services, answers=Down()))
    assert ask(TestClient(app), "sales", "Bluebird").status_code == 200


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
    for path in ("/docs", "/openapi.json", "/conversations"):
        assert client.get(path).json()["error"] == "not_found"


def test_the_evaluation_account_cannot_start_on_aws(monkeypatch: pytest.MonkeyPatch) -> None:
    assert "evaluation" in evaluation_scope(USERS).groups
    monkeypatch.setenv("ECS_CONTAINER_METADATA_URI_V4", "http://169.254.170.2/v4/x")
    with pytest.raises(RuntimeError):
        evaluation_scope(USERS)


def test_one_server_works_on_many_questions_at_once(services: Services) -> None:
    def slow(_: str) -> list[float]:
        time.sleep(0.3)
        return [0.0] * 256

    client = TestClient(create_app(replace(services, embed=slow)))
    with client, ThreadPoolExecutor(AT_ONCE) as pool:
        start = time.perf_counter()
        replies = list(pool.map(lambda _: ask(client, "sales", "x").status_code, range(AT_ONCE)))
    assert set(replies) == {200}
    assert time.perf_counter() - start < 3  # One after another would take 9 seconds.
