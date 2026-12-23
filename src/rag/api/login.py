"""What the rest of the code needs from the login service."""

from dataclasses import dataclass
from typing import Literal, Protocol

Role = Literal["engineer", "sales"]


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
