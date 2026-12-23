from pathlib import Path
from typing import Any

import pytest

from rag.data.access import AccessRules, Label

RULES = AccessRules.load(Path(__file__).parents[2] / "config")


def label(path: str, **fields: Any) -> Label:  # noqa: ANN401
    return RULES.label(path, lambda: fields)


@pytest.mark.parametrize(
    ("path", "group"),
    [
        ("github/redwood/pr-1.json", "engineering"),
        ("github/pr-1.json", "engineering"),
        ("linear/design/DES-1.json", "engineering"),
        ("jira/customer-support/SUP-1.json", "engineering"),
        ("hubspot/company-a.json", "sales"),
        ("hubspot/exports/company-a.json", "sales"),
        ("slack/eng/1.json", "engineering"),
        ("slack/eng-sre/1.json", "engineering"),
        ("slack/product/1.json", "engineering"),
        ("slack/customer-success/1.json", "sales"),
        ("slack/random/1.json", "company"),
        ("slack/finance/1.json", "hidden"),
        ("slack/people-ops/1.json", "hidden"),
        ("slack/vendors/1.json", "hidden"),
        ("slack/1.json", "hidden"),
        ("slack/a-new-channel/1.json", "hidden"),
        ("confluence/eng-infra/runbooks/a.json", "engineering"),
        ("confluence/security-and-compliance/a.json", "engineering"),
        ("confluence/sales-enablement/a.json", "sales"),
        ("confluence/company-handbook/a.json", "company"),
        ("confluence/finance-and-legal/a.json", "hidden"),
        ("google_drive/shared_drives/product/a.json", "engineering"),
        ("google_drive/shared_drives/go-to-market/a.json", "sales"),
        ("google_drive/shared_drives/company/a.json", "company"),
        ("google_drive/shared_drives/people-ops/a.json", "hidden"),
        ("google_drive/shared_drives/a.json", "hidden"),
        ("fireflies/sales-calls/a.json", "sales"),
        ("fireflies/all-hands/a.json", "company"),
        ("fireflies/interviews/a.json", "hidden"),
        ("fireflies/a.json", "hidden"),
        ("a-new-source/a.json", "hidden"),
        ("gmail/ethan_park/a.json", "user:ethan_park"),
        ("gmail/rohan_mehta/a.json", "user:rohan_mehta"),
        ("gmail/ava_chen/a.json", "hidden"),
        ("gmail/a.json", "hidden"),
    ],
)
def test_folder_rules(path: str, group: str) -> None:
    assert label(path).groups == (group,)


@pytest.mark.parametrize(
    ("owner", "collaborators", "groups"),
    [
        ("Ethan Park", [], ("user:ethan_park",)),
        ("Ava Chen", ["Rohan Mehta (Sales)"], ("user:rohan_mehta",)),
        ("Ethan Park", ["Rohan Mehta"], ("user:ethan_park", "user:rohan_mehta")),
        ("Ethan Parker", ["E. Park", "ethan park"], ("hidden",)),
        (None, None, ("hidden",)),
    ],
)
def test_personal_drive_files(
    owner: str | None, collaborators: list[str] | None, groups: tuple[str, ...]
) -> None:
    found = label("google_drive/users/a.json", owner=owner, collaborators=collaborators)
    assert found.groups == groups


@pytest.mark.parametrize(
    "path", ["confluence/eng-sre/a.json", "google_drive/users/a.json", "gmail/ethan_park/a.json"]
)
@pytest.mark.parametrize("value", ["restricted", "Restricted (customer-sensitive)"])
def test_restricted_documents_are_hidden(path: str, value: str) -> None:
    assert label(path, owner="Ethan Park", confidentiality=value).groups == ("hidden",)


@pytest.mark.parametrize("value", ["internal", "", None])
def test_other_confidentiality_uses_the_folder(value: str | None) -> None:
    assert label("confluence/eng-sre/a.json", confidentiality=value).groups == ("engineering",)


def test_overlapping_rules_are_an_error() -> None:
    access = {
        "restricted_prefix": "restricted",
        "folders": {"slack": {"sales": ["eng-*"], "engineering": ["eng-sre"]}},
    }
    with pytest.raises(ValueError, match="more than one"):
        AccessRules(access, {}).label("slack/eng-sre/1.json", dict)


def test_unknown_groups_are_an_error() -> None:
    access = {"restricted_prefix": "restricted", "folders": {"slack": {"admins": ["*"]}}}
    with pytest.raises(ValueError, match="Unknown groups"):
        AccessRules(access, {})
