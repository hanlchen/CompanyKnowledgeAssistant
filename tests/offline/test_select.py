from collections import Counter

import pytest

from rag.data.access import Label
from rag.data.select import Picker, Selection, quotas

SIZES = {"slack": 6000, "gmail": 3000, "wiki": 100}
PATHS = {
    f"{source}-{n}": f"{source}/folder-{n % 5}/{n}.json"
    for source, size in SIZES.items()
    for n in range(size)
}
ANSWERS = ["slack-1", "slack-2", "wiki-3", "gmail-4"]


def label(doc_id: str) -> Label:
    """Nearly all email is hidden, and 1 in 10 of the rest."""
    source, number = doc_id.split("-")
    hidden = int(number) % (30 if source == "gmail" else 10) != 0
    hidden = hidden if source == "gmail" else not hidden
    return Label(("hidden",) if hidden else ("company",), "test")


def select(seed: int = 1) -> Selection:
    picker = Picker(PATHS, label, seed, 0.05)
    picker.answers(ANSWERS)
    picker.random_documents(2000, 50)
    picker.lookalike_documents(300)
    return picker.selection


def test_quotas_add_up_and_respect_the_minimum() -> None:
    result = quotas(SIZES, 2000, 50)
    assert sum(result.values()) == 2000
    assert result["wiki"] == 50
    assert quotas({"a": 10, "b": 1000}, 100, 50)["a"] == 10


def test_same_seed_same_selection() -> None:
    assert select() == select()
    assert select(1).random != select(2).random


def test_totals_and_no_duplicates() -> None:
    selection = select()
    assert len(selection.loaded) == len(ANSWERS) + 2000 + 300
    assert len(set(selection.loaded)) == len(selection.loaded)


def test_hidden_documents_are_loaded_only_as_leak_tests_or_answers() -> None:
    selection = select()
    hidden = {d for d in selection.loaded if not label(d).visible} - set(selection.hidden_answers)
    assert hidden == set(selection.leak_tests)
    share = len(hidden) / (len(hidden) + len(selection.not_loaded))
    assert share == pytest.approx(0.05, abs=0.005)


def test_hidden_answers_are_loaded_and_kept_apart() -> None:
    selection = select()
    assert selection.hidden_answers == ["gmail-4"]
    assert "gmail-4" in selection.loaded
    assert "gmail-4" not in selection.answers + selection.leak_tests


def test_lookalikes_share_a_folder_with_an_answer() -> None:
    def folder(doc_id: str) -> str:
        return PATHS[doc_id].rpartition("/")[0]

    selection = select()
    assert {folder(d) for d in selection.lookalikes} <= {folder(d) for d in selection.answers}
    assert Counter(map(folder, selection.lookalikes))["slack/folder-1"] > 50
