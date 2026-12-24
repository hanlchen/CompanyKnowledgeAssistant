"""Turns the nine source formats into one record shape."""

import json
import re
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import PurePosixPath
from typing import Any

from rag.data.access import Label, place


@dataclass(frozen=True)
class Fields:
    """Where a source keeps its metadata."""

    created: str
    updated: str
    owner: str | None
    people: tuple[str, ...]
    status: str | None = None
    number: str | None = None


FIELDS = {
    "confluence": Fields("created_at", "last_updated", "author", ("reviewers",), "status"),
    "fireflies": Fields(
        "recorded_at", "recorded_at", "redwood_owner", ("redwood_attendees", "customer_attendees")
    ),
    "github": Fields("created_at", "updated_at", "author", ("reviewers",), "state", "pr_number"),
    "gmail": Fields(
        "first_email_at",
        "last_email_at",
        "mailbox_owner",
        ("participants_internal", "participants_external"),
    ),
    "google_drive": Fields("created_at", "last_modified", "owner", ("collaborators",), "status"),
    "hubspot": Fields(
        "created_at", "updated_at", "owner", ("se_assigned", "csm_assigned"), "stage"
    ),
    "jira": Fields("created_at", "updated_at", "assignee", ("reporter",), "status", "key"),
    "linear": Fields("created_at", "updated_at", "assignee", ("creator",), "status", "key"),
    "slack": Fields("first_message_ts", "last_message_ts", None, ("participants",)),
}


@dataclass(frozen=True)
class Section:
    """One text field. Lists such as emails or comments keep one part per item."""

    field: str
    parts: tuple[str, ...]


@dataclass(frozen=True)
class Document:
    doc_id: str
    source: str
    container: str
    path: str
    title: str
    body: tuple[Section, ...]
    owner: str | None
    people: tuple[str, ...]
    created_at: int | None
    updated_at: int | None
    status: str | None
    confidentiality: str | None
    allowed_groups: tuple[str, ...]
    access_rule: str

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)

    @classmethod
    def from_json(cls, line: str) -> "Document":
        fields = json.loads(line)
        body = tuple(Section(s["field"], tuple(s["parts"])) for s in fields.pop("body"))
        lists = {name: tuple(fields.pop(name)) for name in ("people", "allowed_groups")}
        return cls(body=body, **lists, **fields)


def is_benchmark_field(name: str) -> bool:
    """These fields reveal how the benchmark was made. A real company wouldn't have them."""
    return name == "original_location" or name.startswith("dataset_")


def to_seconds(value: object) -> int | None:
    """Read a date, a date with time, or seconds since 1970. Anything else is None."""
    text = str(value or "").strip()
    if re.fullmatch(r"\d{10}(\.\d+)?", text):
        return int(float(text))
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return int((parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)).timestamp())


def fix_line_breaks(text: str) -> str:
    """Some documents hold a written-out "\\n" where every line break should be.

    A text that mainly has real line breaks is left alone: there it is part of some code.
    """
    written_out = text.count("\\n")
    if written_out < 3 or written_out <= text.count("\n"):
        return text
    return text.replace("\\r", "").replace("\\n", "\n").replace("\\t", "\t").replace('\\"', '"')


def _to_text(value: object) -> str:
    if isinstance(value, Mapping):
        return "\n".join(f"{key}: {_to_text(item)}" for key, item in value.items())
    if isinstance(value, list):
        return "\n".join(f"- {_to_text(item)}" for item in value)
    return str(value).strip()


def _section(name: str, value: object) -> Section:
    items = value if isinstance(value, list) else [value]
    texts = (fix_line_breaks(_to_text(item)).strip() for item in items)
    return Section(name, tuple(text for text in texts if text))


def _title(raw: Mapping[str, Any], source: str, path: str, number: str | None) -> str:
    field = str(raw.get("title_field_name") or "")
    title = "" if is_benchmark_field(field) else str(raw.get(field) or "").strip()
    if source == "slack" or not title:
        # Slack's title is only the channel. The file name describes the thread.
        name = PurePosixPath(path).stem
        title = re.sub(r"^[\d.]+-", "", name).replace("-", " ").replace("_", " ")
    if number and number not in title:
        title = f"PR {number}: {title}" if source == "github" else f"{number}: {title}"
    return title


def normalize(doc_id: str, path: str, raw: Mapping[str, Any], label: Label) -> Document:
    source, container = place(path)
    fields = FIELDS[source]
    people: list[str] = []
    for name in fields.people:
        value = raw.get(name) or []
        people += [str(v) for v in value] if isinstance(value, list) else [str(value)]
    sections = [
        _section(name, raw[name])
        for name in raw.get("content_field_names") or []
        if raw.get(name) and not is_benchmark_field(name)
    ]

    def text(name: str | None) -> str | None:
        return str(raw[name]).strip() or None if name and raw.get(name) else None

    return Document(
        doc_id=doc_id,
        source=source,
        container=container,
        path=path,
        title=_title(raw, source, path, text(fields.number)),
        body=tuple(section for section in sections if section.parts),
        owner=text(fields.owner),
        people=tuple(dict.fromkeys(people)),
        created_at=to_seconds(raw.get(fields.created)),
        updated_at=to_seconds(raw.get(fields.updated)),
        status=text(fields.status),
        confidentiality=text("confidentiality"),
        allowed_groups=label.groups,
        access_rule=label.rule,
    )
