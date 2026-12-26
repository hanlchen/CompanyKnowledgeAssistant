"""The one way to search. Every search has an access filter and a second check."""

import logging
from collections import Counter, defaultdict
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from hashlib import sha256

from rag.search.access import Scope
from rag.search.interface import Chunk, SearchHit, SearchIndex

log = logging.getLogger(__name__)

LONGEST_QUERY = 1024
"""The S3 Vectors limit for search text, in characters."""
KEYWORD_WEIGHT = 2
"""Keyword search is the stronger one on this data. AWS's own hybrid search counts both the same."""
RRF_K = 60
DEPTH = 100
"""Chunks from each search. S3 Vectors returns 100 at most."""
DOCUMENTS = 20
KEPT = 24
PER_DOCUMENT = 2
"""Only for comparing searches. The chatbot uses `read_more`."""
FULL_DOCUMENTS = 5
FULL_CHUNKS = 6
EARLIER_DOCUMENTS = 2
"""For a follow-up: the last documents that earlier answers cited."""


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
    documents: Sequence[str] = (),
) -> list[SearchHit]:
    """`documents` searches only inside those, still with the access filter."""
    hits = index.query(
        where=scope.filter(documents),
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
    index: SearchIndex, scope: Scope, text: str, vector: Sequence[float], limit: int = DEPTH
) -> list[SearchHit]:
    """Search by keyword and by meaning at the same time, and merge the two lists by document."""
    # The copied context carries the trace ID into the two threads, for their log lines.
    with ThreadPoolExecutor(2) as pool:
        keyword = pool.submit(copy_context().run, search, index, scope, text=text, limit=limit)
        meaning = pool.submit(copy_context().run, search, index, scope, vector=vector, limit=limit)
        return merge(keyword.result(), meaning.result())


def merge(keyword: Sequence[SearchHit], meaning: Sequence[SearchHit]) -> list[SearchHit]:
    """Reciprocal Rank Fusion of documents, with more weight for keyword search.

    A document is shown by its best chunk in each list, so by one or two chunks. First the best
    chunk of every document, then the second chunks.
    """
    scores, found = Counter[str](), defaultdict[str, list[SearchHit]](list)
    for hits, weight in ((keyword, KEYWORD_WEIGHT), (meaning, 1)):
        best: dict[str, SearchHit] = {}
        for hit in hits:
            best.setdefault(hit.chunk.doc_id, hit)
        for place, (doc_id, hit) in enumerate(best.items(), start=1):
            score = weight / (RRF_K + place)
            scores[doc_id] += score  # type: ignore[assignment]
            found[doc_id].append(SearchHit(hit.chunk, score))
    first, second = list[SearchHit](), list[SearchHit]()
    for doc_id, _ in scores.most_common(DOCUMENTS):
        hits = sorted(found[doc_id], key=lambda hit: -hit.score)
        first.append(hits[0])
        second += [hit for hit in hits[1:] if hit.chunk.key != hits[0].chunk.key]
    return first + second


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


def read_more(
    index: SearchIndex,
    scope: Scope,
    vector: Sequence[float],
    hits: Sequence[SearchHit],
    limit: int = KEPT,
    earlier: Sequence[str] = (),
) -> list[SearchHit]:
    """The chunks the answer model reads: most of the best documents, then the best chunk of others.

    The right document is often found by a chunk that doesn't hold the answer. A long document gives
    the chunks closest to the question. The chunks of a document stay together, in its own order.

    `earlier` are documents that must be among the best ones, most likely first: a follow-up is
    usually about the document of the last answer. They pass the same access filter.
    """
    first: dict[str, SearchHit] = {}
    for hit in hits:
        first.setdefault(hit.chunk.doc_id, hit)
    best = list(dict.fromkeys([*earlier[:EARLIER_DOCUMENTS], *first]))[:FULL_DOCUMENTS]
    if not best:
        return []
    inside = {doc_id: [first[doc_id]] if doc_id in first else [] for doc_id in best}
    for hit in search(index, scope, vector=vector, limit=DEPTH, documents=best):
        chosen = inside[hit.chunk.doc_id]
        if len(chosen) < FULL_CHUNKS and hit.chunk.key not in {h.chunk.key for h in chosen}:
            chosen.append(hit)
    result = [
        hit for chosen in inside.values() for hit in sorted(chosen, key=lambda hit: hit.chunk.key)
    ]
    return [*result, *(hit for doc_id, hit in first.items() if doc_id not in inside)][:limit]


def fingerprint(chunk: Chunk) -> str:
    return sha256(chunk.text.encode()).hexdigest()


def readable(index: SearchIndex, scope: Scope, keys: Sequence[str]) -> dict[str, str]:
    """The fingerprint today of each of these chunks that the user may still read."""
    return {chunk.key: fingerprint(chunk) for chunk in index.read(keys) if scope.allows(chunk)}
