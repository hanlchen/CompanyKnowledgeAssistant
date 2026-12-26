"""Re-sync: whoever lost a document can't find it, whenever the run stops."""

from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from fakes import HashEmbedder
from test_load import PRICE, FakeS3Vectors

from rag.index.embed import VectorStore
from rag.index.load import Manifest, listed, load
from rag.index.sync import TooManyError, check_size, compare, remove
from rag.models.spending import Allowance
from rag.search.access import Scope
from rag.search.interface import Chunk
from rag.search.s3_vectors import S3VectorsIndex

SALES, ENGINEER = (Scope(frozenset({"company", group})) for group in ("sales", "engineering"))


def doc(name: str, *texts: str, groups: tuple[str, ...] = ("company",)) -> list[Chunk]:
    return [
        Chunk(f"{name}#{n:04}", name, name, f"{name}\n{text}", "slack", "general", groups)
        for n, text in enumerate(texts, start=1)
    ]


class Index(FakeS3Vectors):
    broken = False

    def delete_vectors(self, *, keys: list[str], **_: Any) -> None:  # noqa: ANN401
        if self.broken:
            raise ConnectionError
        for key in keys:
            del self.stored[key]


class Place:
    def __init__(self, folder: Path) -> None:
        self.client = Index()
        self.store = VectorStore(folder / "v.sqlite")
        self.manifest = Manifest(folder / "m.sqlite", "i")

    def free(self, chunks: list[Chunk]) -> int:
        """What `rag sync` does. Returns the number of removed chunks."""
        lost = compare(chunks, listed(self.client, "b", "i")).lost
        remove(lost, self.manifest, self.client, "b", "i")
        return len(lost)

    def paid(self, chunks: list[Chunk]) -> bool:
        """What `rag paid sync` does."""
        changes = compare(chunks, listed(self.client, "b", "i"))
        assert not changes.lost
        for chunk in chunks:
            self.store.save(chunk.text, HashEmbedder().embed(chunk.text))
        remove(changes.edited, self.manifest, self.client, "b", "i")
        allowance, client = Allowance(Decimal(1)), self.client
        return load(
            chunks, self.store, self.manifest, client, "b", "i", allowance, PRICE, lambda _: None
        )

    def seen(self, scope: Scope) -> set[str]:
        hits = S3VectorsIndex(self.client, "b", "i").query(where=scope.filter(), text="x")
        return {hit.chunk.text.partition("\n")[2] for hit in hits}


@pytest.fixture
def place(tmp_path: Path) -> Place:
    place = Place(tmp_path)
    assert place.paid([*A, *B, *C])
    return place


A, B, C = doc("a", "a1", "a2"), doc("b", "b1", "b2"), doc("c", "c1", groups=("sales",))


def test_nothing_changed(place: Place) -> None:
    written = place.client.written
    assert place.free([*A, *B, *C]) == 0
    assert place.paid([*A, *B, *C]) and place.client.written == written


def test_a_deleted_document_goes_at_once(place: Place) -> None:
    assert place.free([*A, *C]) == 2
    assert place.seen(SALES) == {"a1", "a2", "c1"}
    assert place.paid([*A, *C])


def test_lost_access_works_before_anything_is_paid(place: Place) -> None:
    narrowed = [replace(chunk, allowed_groups=("sales",)) for chunk in B]
    assert place.free([*A, *narrowed, *C]) == 2
    assert place.seen(ENGINEER) == {"a1", "a2"}
    assert place.paid([*A, *narrowed, *C])
    assert place.seen(ENGINEER) == {"a1", "a2"} and {"b1", "b2"} <= place.seen(SALES)


def test_swapped_access_counts_as_lost(place: Place) -> None:
    swapped = [replace(chunk, allowed_groups=("engineering",)) for chunk in C]
    assert place.free([*A, *B, *swapped]) == 1
    assert place.paid([*A, *B, *swapped])
    assert "c1" not in place.seen(SALES) and "c1" in place.seen(ENGINEER)


def test_wider_access_needs_no_removal(place: Place) -> None:
    wider = [replace(chunk, allowed_groups=("engineering", "sales")) for chunk in C]
    assert place.free([*A, *B, *wider]) == 0
    assert place.paid([*A, *B, *wider]) and "c1" in place.seen(ENGINEER)


def test_an_edited_and_shorter_document_leaves_nothing_old(place: Place) -> None:
    edited = doc("b", "new")
    assert place.free([*A, *edited, *C]) == 0
    assert "b1" in place.seen(SALES)  # The old text stays until the new one is ready.
    assert place.paid([*A, *edited, *C])
    assert place.seen(SALES) == {"a1", "a2", "new", "c1"}


def test_a_new_document(place: Place) -> None:
    assert place.paid([*A, *B, *C, *doc("d", "d1")]) and "d1" in place.seen(SALES)


def test_a_crash_never_leaves_old_access(place: Place) -> None:
    narrowed = [*A, *(replace(chunk, allowed_groups=("sales",)) for chunk in B), *C]
    place.client.broken = True
    with pytest.raises(ConnectionError):
        place.free(narrowed)
    place.client.broken = False
    assert place.free(narrowed) == 2
    place.client._left = 0
    with pytest.raises(ConnectionError):
        place.paid(narrowed)
    assert place.seen(ENGINEER) == {"a1", "a2"}
    place.client._left = 9
    assert place.paid(narrowed) and {"b1", "b2"} <= place.seen(SALES)


def test_an_empty_file_does_not_empty_the_index(place: Place) -> None:
    found = listed(place.client, "b", "i")
    with pytest.raises(TooManyError, match="3 of 3"):
        check_size(compare([], found), found)
    check_size(compare([*A, *B], found), found)
