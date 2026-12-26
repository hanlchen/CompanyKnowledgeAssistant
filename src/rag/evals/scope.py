"""The evaluation account. It is only used on the laptop and must never be deployed."""

import os
from collections.abc import Mapping
from typing import Any

from rag.data.access import EVALUATION
from rag.search.access import Scope


def evaluation_scope(users: Mapping[str, Any]) -> Scope:
    """Everything either test user may read, plus the hidden answer documents."""
    # AWS sets this in every container it runs, so nobody has to remember a setting.
    if any(name.startswith("ECS_CONTAINER_METADATA_URI") for name in os.environ):
        raise RuntimeError("The evaluation account can't be used in a deployed app")
    groups = {EVALUATION}
    for person in users.values():
        groups |= {*person["groups"], f"user:{person['id']}"}
    return Scope(frozenset(groups))
