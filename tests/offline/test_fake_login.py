import time

import jwt
import pytest
from fakes import LocalLogin

from rag.api.login import InvalidTokenError, NoRoleError


@pytest.fixture(scope="module")
def login() -> LocalLogin:
    return LocalLogin()


@pytest.mark.parametrize("role", ["engineer", "sales"])
def test_valid_token(role: str, login: LocalLogin) -> None:
    user = login.verify(login.issue(role, [role]))
    assert (user.username, user.role) == (role, role)


@pytest.mark.parametrize(
    "changes",
    [
        {"exp": int(time.time()) - 60},
        {"iss": "https://elsewhere.test"},
        {"aud": "another-app"},
        {"token_use": "access"},
    ],
    ids=["expired", "wrong issuer", "wrong audience", "wrong type"],
)
def test_bad_claims_are_refused(changes: dict[str, object], login: LocalLogin) -> None:
    with pytest.raises(InvalidTokenError):
        login.verify(login.issue("sales", ["sales"], **changes))


def test_forged_tokens_are_refused(login: LocalLogin) -> None:
    claims = jwt.decode(login.issue("sales", ["engineer"]), options={"verify_signature": False})
    other_key = LocalLogin().issue("sales", ["engineer"])
    unsigned = jwt.encode(claims, None, algorithm="none")
    for token in (other_key, unsigned, "", "not-a-token"):
        with pytest.raises(InvalidTokenError):
            login.verify(token)


@pytest.mark.parametrize("groups", [[], ["admin"], ["engineer", "sales"]])
def test_exactly_one_known_role_is_needed(groups: list[str], login: LocalLogin) -> None:
    with pytest.raises(NoRoleError):
        login.verify(login.issue("someone", groups))
