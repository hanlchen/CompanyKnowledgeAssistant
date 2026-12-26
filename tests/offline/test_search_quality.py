"""A small, free check that a change to the search code didn't make it worse.

It covers our merging, filtering and reading, on made-up documents with stand-ins for AWS. How good
the real search is, only the 100 questions can tell.
"""

import pytest
from fakes import HashEmbedder, MemoryIndex

from rag.search.access import Scope
from rag.search.search import hybrid, read_more

SCOPES = {
    "engineer": Scope(frozenset({"company", "engineering", "user:ethan_park"})),
    "sales": Scope(frozenset({"company", "sales", "user:rohan_mehta"})),
}
QUESTIONS = [
    ("engineer", "After how many retries does the queue worker stop?", "eng-01"),
    ("engineer", "What does RELAY_RETRY_LIMIT mean?", "eng-01"),
    ("engineer", "What is ENG-1042 about?", "eng-02"),
    ("engineer", "How long does the cache take to warm up after a deploy?", "eng-02"),
    ("engineer", "Why do requests time out in the west region?", "eng-03"),
    ("engineer", "Which release was rolled back?", "eng-04"),
    ("engineer", "How do I restart a router safely?", "eng-05"),
    ("engineer", "How many more servers do we need?", "eng-06"),
    ("engineer", "When is my review meeting?", "own-01"),
    ("sales", "What is the expected contract value for Bluebird Logistics?", "sal-01"),
    ("sales", "How many users did Bluebird want in the pilot?", "sal-02"),
    ("sales", "What discount can we offer for a one year contract?", "sal-03"),
    ("sales", "What should a pitch start with?", "sal-04"),
    ("sales", "When does the spring campaign start?", "sal-05"),
    ("sales", "When is my commission paid?", "own-02"),
    ("sales", "How many days of holiday do I get?", "all-01"),
    ("engineer", "Where is the office moving to?", "all-02"),
    ("sales", "How much may a hotel cost?", "all-04"),
]


def places(index: MemoryIndex, embedder: HashEmbedder) -> list[int]:
    """Where the right document came for each question. 99 if it wasn't found."""
    result = []
    for role, question, right in QUESTIONS:
        hits = hybrid(index, SCOPES[role], question, embedder.embed(question))
        order = list(dict.fromkeys(hit.chunk.doc_id for hit in hits))
        result.append(order.index(right) + 1 if right in order else 99)
    return result


def test_the_right_document_comes_first(index: MemoryIndex, embedder: HashEmbedder) -> None:
    found = places(index, embedder)
    assert sum(place == 1 for place in found) >= 17
    assert max(found) <= 3


@pytest.mark.parametrize(("role", "question", "right"), QUESTIONS)
def test_the_right_document_is_read(
    index: MemoryIndex, embedder: HashEmbedder, role: str, question: str, right: str
) -> None:
    vector = embedder.embed(question)
    hits = hybrid(index, SCOPES[role], question, vector)
    read = read_more(index, SCOPES[role], vector, hits, limit=3)
    assert right in {hit.chunk.doc_id for hit in read}
