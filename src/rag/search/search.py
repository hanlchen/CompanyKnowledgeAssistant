"""The one way to search. Every search has an access filter and a second check."""

import logging
from collections.abc import Sequence

from rag.search.access import Scope
from rag.search.interface import SearchHit, SearchIndex

log = logging.getLogger(__name__)

LONGEST_QUERY = 1024
"""The S3 Vectors limit for search text, in characters."""


def shorten_query(text: str) -> str:
    """Cut a long query at a word."""
    if len(text) <= LONGEST_QUERY:
        return text
    return text[: LONGEST_QUERY + 1].rsplit(maxsplit=1)[0][:LONGEST_QUERY]


def search(
    index: SearchIndex,
    scope: Scope,
    *,
    text: str | None = None,
    vector: Sequence[float] | None = None,
    limit: int = 50,
) -> list[SearchHit]:
    hits = index.query(
        where=scope.filter(),
        text=None if text is None else shorten_query(text),
        vector=vector,
        limit=limit,
    )
    allowed = [hit for hit in hits if scope.allows(hit.chunk)]
    for hit in hits:
        if not scope.allows(hit.chunk):
            # The key only: a title could reveal what the document is about.
            log.error("SECURITY: the search filter let through %s", hit.chunk.key)
    return allowed
