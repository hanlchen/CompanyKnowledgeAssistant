from typing import Any

import pytest
from fakes import HashEmbedder, MemoryIndex

from rag.search.interface import Chunk

MODES = ["text", "vector", "hybrid"]
SALES = ["company", "sales", "user:rohan_mehta"]
ENGINEER = ["company", "engineering", "user:ethan_park"]


def groups(*names: str) -> dict[str, Any]:
    return {"$or": [{"allowed_groups": {"$eq": name}} for name in names]}


def ask(mode: str, question: str, embedder: HashEmbedder) -> dict[str, Any]:
    wanted: dict[str, Any] = {}
    if mode != "vector":
        wanted["text"] = question
    if mode != "text":
        wanted["vector"] = embedder.embed(question)
    return wanted


@pytest.mark.parametrize("mode", MODES)
def test_finds_the_right_document(mode: str, index: MemoryIndex, embedder: HashEmbedder) -> None:
    question = "What raises RELAY_RETRY_LIMIT in the queue worker?"
    hits = index.query(where=groups(*ENGINEER), **ask(mode, question, embedder))
    assert hits[0].chunk.doc_id == "eng-01"


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("user_groups", [SALES, ENGINEER])
@pytest.mark.parametrize(
    "question",
    ["router restart incident", "Bluebird pilot discount", "secret budget Marigold", "commission"],
)
def test_returns_only_allowed_documents(
    mode: str, user_groups: list[str], question: str, index: MemoryIndex, embedder: HashEmbedder
) -> None:
    hits = index.query(where=groups(*user_groups), **ask(mode, question, embedder))
    assert all(set(hit.chunk.allowed_groups) & set(user_groups) for hit in hits)


def test_vector_search_reaches_every_allowed_document(
    index: MemoryIndex, embedder: HashEmbedder, chunks: list[Chunk]
) -> None:
    hits = index.query(where=groups(*SALES), vector=embedder.embed("spring"))
    expected = {c.key for c in chunks if set(c.allowed_groups) & set(SALES)}
    assert {hit.chunk.key for hit in hits} == expected


def test_limit(index: MemoryIndex, embedder: HashEmbedder) -> None:
    assert len(index.query(where=groups(*SALES), vector=embedder.embed("spring"), limit=3)) == 3


@pytest.mark.parametrize(
    "where",
    [
        {},
        {"$or": []},
        {"allowed_groups": "company"},
        {"allowed_groups": {"$in": ["company"]}},
        {"$or": [{"allowed_groups": {"$eq": "company"}}, {"$bad": []}]},
    ],
)
def test_empty_or_unknown_filters_are_refused(where: dict[str, Any], index: MemoryIndex) -> None:
    with pytest.raises(ValueError):
        index.query(where=where, text="router")


def test_the_filter_is_required(index: MemoryIndex) -> None:
    with pytest.raises(TypeError):
        index.query(text="router")  # type: ignore[call-arg]


def test_text_or_vector_is_required(index: MemoryIndex) -> None:
    with pytest.raises(ValueError):
        index.query(where=groups("company"))
