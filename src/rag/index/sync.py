"""Brings the index in line with the documents of today. What a user lost goes first."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from rag.index.load import BATCH, Manifest, Stored
from rag.search.interface import Chunk
from rag.search.search import fingerprint

MOST_REMOVED = 0.1
"""A larger share is more likely a broken file than a real change."""


class TooManyError(Exception):
    """The run would delete a large part of the index."""


@dataclass(frozen=True)
class Changes:
    """Keys that are in the index now and have to go."""

    lost: list[str]
    """The document is gone, or somebody lost access to it. This never waits for an approval."""
    edited: list[str]
    """The text changed. These go once the new text is embedded."""


def document_of(key: str) -> str:
    return key.rpartition("#")[0]


def compare(chunks: Sequence[Chunk], found: Mapping[str, Stored]) -> Changes:
    wanted = {chunk.key: chunk for chunk in chunks}
    groups = {chunk.doc_id: set(chunk.allowed_groups) for chunk in chunks}
    lost_documents = {
        document_of(key)
        for key, stored in found.items()
        if not stored.groups <= groups.get(document_of(key), set())
    }
    edited_documents = {
        document_of(key)
        for key, stored in found.items()
        if key not in wanted or stored.text != fingerprint(wanted[key])
    } - lost_documents
    return Changes(
        [key for key in found if document_of(key) in lost_documents],
        [key for key in found if document_of(key) in edited_documents],
    )


def check_size(changes: Changes, found: Iterable[str]) -> None:
    lost, all_of_them = ({document_of(key) for key in keys} for keys in (changes.lost, found))
    if len(lost) > max(1, MOST_REMOVED * len(all_of_them)):
        raise TooManyError(f"This would remove {len(lost)} of {len(all_of_them)} documents")


def remove(
    keys: Sequence[str],
    manifest: Manifest,
    client: Any,  # noqa: ANN401
    bucket: str,
    index: str,
) -> None:
    # Forgotten first, so that after a crash the next run writes them again.
    manifest.forget(keys)
    for start in range(0, len(keys), BATCH):
        batch = list(keys[start : start + BATCH])
        client.delete_vectors(vectorBucketName=bucket, indexName=index, keys=batch)
