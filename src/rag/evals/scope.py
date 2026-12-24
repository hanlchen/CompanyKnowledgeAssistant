"""The evaluation account. It is only used on the laptop and must never be deployed."""

from collections.abc import Mapping
from typing import Any

from rag.data.access import EVALUATION
from rag.search.access import Scope


def evaluation_scope(users: Mapping[str, Any]) -> Scope:
    """Everything either test user may read, plus the hidden answer documents."""
    groups = {EVALUATION}
    for person in users.values():
        groups |= {*person["groups"], f"user:{person['id']}"}
    return Scope(frozenset(groups))
