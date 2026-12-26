"""Who is asking. The name and the role come only from a signed login token."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal, Protocol, get_args

import jwt

Role = Literal["engineer", "sales"]
CLOCK_DRIFT = 10
"""Seconds this computer's clock may differ from the login service's."""


class InvalidTokenError(Exception):
    """The token is missing, forged, expired or not meant for this app."""


class NoRoleError(Exception):
    """The token is valid, but doesn't have exactly one known role."""


@dataclass(frozen=True)
class User:
    id: str
    username: str
    role: Role


class TokenVerifier(Protocol):
    def verify(self, token: str) -> User:
        """Return the signed-in user. Raises InvalidTokenError or NoRoleError."""
        ...


class SignedTokens:
    """Checks Cognito ID tokens. `key_for` gives the public key that a token names."""

    def __init__(self, issuer: str, audience: str, key_for: Callable[[str], Any]) -> None:
        self._issuer, self._audience, self._key_for = issuer, audience, key_for

    def verify(self, token: str) -> User:
        try:
            claims = jwt.decode(
                token,
                self._key_for(token),
                algorithms=["RS256"],
                issuer=self._issuer,
                audience=self._audience,
                leeway=CLOCK_DRIFT,
                options={"require": ["exp", "iss", "aud", "sub", "cognito:username"]},
            )
        except jwt.PyJWKClientConnectionError:
            raise  # The login service is down. That says nothing about the token.
        except jwt.PyJWTError as error:
            raise InvalidTokenError(type(error).__name__) from None
        if claims.get("token_use") != "id":
            raise InvalidTokenError("Not an ID token")
        roles = [group for group in claims.get("cognito:groups", []) if group in get_args(Role)]
        if len(roles) != 1:
            raise NoRoleError
        return User(claims["sub"], claims["cognito:username"], roles[0])


def cognito(issuer: str, client_id: str) -> SignedTokens:
    keys = jwt.PyJWKClient(f"{issuer}/.well-known/jwks.json", timeout=5)
    return SignedTokens(issuer, client_id, lambda token: keys.get_signing_key_from_jwt(token).key)
