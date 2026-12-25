"""The one way to search. Every search has an access filter and a second check."""

import logging
from collections import Counter
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor

from rag.search.access import Scope
from rag.search.interface import SearchHit, SearchIndex

log = logging.getLogger(__name__)

LONGEST_QUERY = 1024
"""The S3 Vectors limit for search text, in characters."""
KEYWORD_WEIGHT = 2
"""Keyword search is the stronger one on this data. AWS's own hybrid search counts both the same."""
RRF_K = 60
KEPT = 24
PER_DOCUMENT = 2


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


def hybrid(
    index: SearchIndex, scope: Scope, text: str, vector: Sequence[float], limit: int = 50
) -> list[SearchHit]:
    """Search by keyword and by meaning at the same time, and merge the two lists by place."""
    with ThreadPoolExecutor(2) as pool:
        keyword = pool.submit(search, index, scope, text=text, limit=limit)
        meaning = pool.submit(search, index, scope, vector=vector, limit=limit)
        return merge(keyword.result(), meaning.result())[:limit]


def merge(keyword: Sequence[SearchHit], meaning: Sequence[SearchHit]) -> list[SearchHit]:
    """Reciprocal Rank Fusion, with more weight for keyword search."""
    chunks, scores = {}, Counter[str]()
    for hits, weight in ((keyword, KEYWORD_WEIGHT), (meaning, 1)):
        for place, hit in enumerate(hits, start=1):
            chunks[hit.chunk.key] = hit.chunk
            scores[hit.chunk.key] += weight / (RRF_K + place)  # type: ignore[assignment]
    return [SearchHit(chunks[key], score) for key, score in scores.most_common()]


def keep(hits: Sequence[SearchHit], limit: int = KEPT) -> list[SearchHit]:
    """The first hits, with only a few from the same document."""
    result: list[SearchHit] = []
    used: Counter[str] = Counter()
    for hit in hits:
        if len(result) == limit:
            break
        if used[hit.chunk.doc_id] < PER_DOCUMENT:
            used[hit.chunk.doc_id] += 1
            result.append(hit)
    return result
