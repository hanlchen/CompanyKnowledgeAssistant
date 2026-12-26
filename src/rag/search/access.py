"""Who may see what, at search time. This is the only place that builds the access filter."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from rag.api.login import User
from rag.data.access import EVALUATION, GROUPS, HIDDEN
from rag.search.interface import Chunk, Filter


class AccessError(Exception):
    """The scope is empty or holds a group it must not have. Nothing is searched."""


@dataclass(frozen=True)
class Scope:
    """The groups one search may read."""

    groups: frozenset[str]

    def __post_init__(self) -> None:
        if not self.groups:
            raise AccessError("A search needs at least one group")
        for group in self.groups:
            person = group.startswith("user:") and len(group) > len("user:")
            if group == HIDDEN or not (person or group in GROUPS | {EVALUATION}):
                raise AccessError(f"Not a group anyone can have: {group!r}")

    def filter(self, documents: Sequence[str] = ()) -> Filter:
        """The access filter. `documents` narrows it further, and never widens it."""
        groups = {"$or": [{"allowed_groups": {"$eq": group}} for group in sorted(self.groups)]}
        if not documents:
            return groups
        wanted = {"$or": [{"doc_id": {"$eq": doc_id}} for doc_id in documents]}
        return {"$and": [groups, wanted]}

    def allows(self, chunk: Chunk) -> bool:
        return not self.groups.isdisjoint(chunk.allowed_groups)


def load_users(config: Path) -> Mapping[str, Any]:
    return yaml.safe_load((config / "users.yaml").read_text())


def user_scope(user: User, users: Mapping[str, Any]) -> Scope:
    """The scope of a signed-in user. Both the name and the role come from the checked token."""
    person = users.get(user.username)
    if person is None or user.username != user.role:
        raise AccessError("This login has no access")
    scope = Scope(frozenset({*person["groups"], f"user:{person['id']}"}))
    if EVALUATION in scope.groups:
        raise AccessError("Only the evaluation account may have this group")
    return scope
