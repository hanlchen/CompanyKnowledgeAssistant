"""What the rest of the code needs from a search index."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

Filter = Mapping[str, Any]
"""An S3 Vectors metadata filter, e.g. {"$or": [{"allowed_groups": {"$eq": "company"}}]}."""


@dataclass(frozen=True)
class Chunk:
    """One piece of a document, as stored in the index."""

    key: str
    doc_id: str
    title: str
    text: str
    source: str
    container: str
    allowed_groups: tuple[str, ...]
    status: str | None = None
    created_at: int | None = None
    updated_at: int | None = None


@dataclass(frozen=True)
class SearchHit:
    chunk: Chunk
    score: float


class SearchIndex(Protocol):
    def query(
        self,
        *,
        where: Filter,
        text: str | None = None,
        vector: Sequence[float] | None = None,
        limit: int = 50,
    ) -> list[SearchHit]:
        """Return the best hits first.

        Text alone is a keyword search, a vector alone is a meaning search, both is hybrid.
        `where` is required so that no search can forget the access filter.
        """
        ...

    def read(self, keys: Sequence[str]) -> list[Chunk]:
        """The chunks with these keys, without an access check. Only `search.readable` uses it."""
        ...
