"""Decides which groups may see a document. The rules are in config/access.yaml."""

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

import yaml

HIDDEN = "hidden"
EVALUATION = "evaluation"
"""Added to hidden answer documents. Only the local evaluation account has this group."""
GROUPS = {"company", "engineering", "sales", HIDDEN}


@dataclass(frozen=True)
class Label:
    groups: tuple[str, ...]
    rule: str

    @property
    def visible(self) -> bool:
        return HIDDEN not in self.groups


def place(path: str) -> tuple[str, str]:
    """Split a benchmark path into source and container (channel, space, repo, mailbox...)."""
    parts = path.split("/")
    source, folders = parts[0], parts[1:-1]
    if source == "google_drive" and folders[:1] == ["users"]:
        return source, "personal"
    if source == "google_drive" and folders[:1] == ["shared_drives"]:
        folders = folders[1:]
    return source, folders[0] if folders else ""


def full_name(person: object) -> str:
    """Drop a role or address after the name: "Ethan Park (SRE)" is "Ethan Park"."""
    return re.sub(r"\s*[(<].*", "", str(person)).strip()


class AccessRules:
    def __init__(self, access: Mapping[str, Any], users: Mapping[str, Any]) -> None:
        self._restricted = access["restricted_prefix"]
        self._folders = access["folders"]
        self._people = {user["name"]: user["id"] for user in users.values()}
        for source, groups in self._folders.items():
            if unknown := set(groups) - GROUPS:
                raise ValueError(f"Unknown groups for {source}: {unknown}")

    @classmethod
    def load(cls, config: Path) -> "AccessRules":
        return cls(
            yaml.safe_load((config / "access.yaml").read_text()),
            yaml.safe_load((config / "users.yaml").read_text()),
        )

    def label(self, path: str, read: Callable[[], Mapping[str, Any]]) -> Label:
        """`read` opens the document. It is only called if the path alone can't decide."""
        label = self._by_place(path, read)
        if label.visible and self._is_restricted(read()):
            return Label((HIDDEN,), "marked restricted")
        return label

    def _by_place(self, path: str, read: Callable[[], Mapping[str, Any]]) -> Label:
        source, container = place(path)
        if source == "gmail":
            if container in self._people.values():
                return Label((f"user:{container}",), "own mailbox")
            return Label((HIDDEN,), "someone else's mailbox")
        if (source, container) == ("google_drive", "personal"):
            document = read()
            names = [document.get("owner"), *(document.get("collaborators") or [])]
            owners = {self._people[n] for n in map(full_name, names) if n in self._people}
            if owners:
                return Label(tuple(f"user:{o}" for o in sorted(owners)), "own Drive file")
            return Label((HIDDEN,), "someone else's Drive file")
        matching = [
            group
            for group, patterns in self._folders.get(source, {}).items()
            if any(fnmatchcase(container, pattern) for pattern in patterns)
        ]
        if len(matching) > 1:
            raise ValueError(f"{source}/{container} matches more than one group: {matching}")
        if not matching:
            return Label((HIDDEN,), "no rule")
        return Label((matching[0],), f"{source} folder")

    def _is_restricted(self, document: Mapping[str, Any]) -> bool:
        value = str(document.get("confidentiality") or "")
        return value.strip().lower().startswith(self._restricted)
