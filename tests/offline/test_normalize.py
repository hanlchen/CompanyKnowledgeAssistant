from typing import Any

import pytest

from rag.data.access import Label
from rag.data.normalize import Document, normalize, to_seconds

LABEL = Label(("engineering",), "test")


def make(path: str, **raw: Any) -> Document:  # noqa: ANN401
    return normalize("dsid_1", path, raw, LABEL)


def test_ticket() -> None:
    document = make(
        "jira/customer-support/SUP-7-slow.json",
        key="SUP-7",
        summary="Slow requests",
        title_field_name="summary",
        content_field_names=["description", "comments"],
        description="It is slow.",
        comments=["Ana: looking", "", "Lee: fixed"],
        reporter="Ana",
        assignee="Lee",
        status="Resolved",
        created_at="2026-03-11",
        updated_at="2026-03-12",
    )
    assert document.title == "SUP-7: Slow requests"
    assert [(s.field, s.parts) for s in document.body] == [
        ("description", ("It is slow.",)),
        ("comments", ("Ana: looking", "Lee: fixed")),
    ]
    assert (document.owner, document.people, document.status) == ("Lee", ("Ana",), "Resolved")
    assert document.updated_at is not None and document.created_at is not None
    assert document.updated_at - document.created_at == 86400


def test_slack_title_comes_from_the_file_name() -> None:
    document = make(
        "slack/eng/1799999555-cache-warmup-plan.json", channel="eng", title_field_name="channel"
    )
    assert (document.title, document.container) == ("cache warmup plan", "eng")


def test_benchmark_fields_are_never_used() -> None:
    document = make(
        "github/relay/pr-5-retry-limit.json",
        title_field_name="original_location",
        original_location="SECRET-PLACE",
        content_field_names=["description", "original_location", "dataset_noise_document"],
        description="Adds a limit.",
        dataset_noise_document="SECRET-NOISE",
    )
    assert "SECRET" not in document.to_json()
    assert document.title == "pr 5 retry limit"


@pytest.mark.parametrize(
    ("value", "seconds"),
    [
        ("1970-01-02", 86400),
        ("1970-01-01T01:00:00Z", 3600),
        ("1970-01-01T00:00:00-01:00", 3600),
        ("1799999555", 1799999555),
        ("179999955500", None),
        ("next week", None),
        (None, None),
    ],
)
def test_dates(value: object, seconds: int | None) -> None:
    assert to_seconds(value) == seconds
