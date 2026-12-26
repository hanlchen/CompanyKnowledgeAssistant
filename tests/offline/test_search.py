import logging
import re
from pathlib import Path
from typing import Any

import pytest
from fakes import HashEmbedder, MemoryIndex

from rag.api.login import User
from rag.evals.scope import evaluation_scope
from rag.search.access import AccessError, Scope, load_users, user_scope
from rag.search.interface import Chunk, SearchHit
from rag.search.search import (
    DOCUMENTS,
    FULL_CHUNKS,
    FULL_DOCUMENTS,
    hybrid,
    keep,
    merge,
    read_more,
    search,
    shorten_query,
)

ROOT = Path(__file__).parents[2]
USERS = load_users(ROOT / "config")
ENGINEER = User("1", "engineer", "engineer")
SALES = User("2", "sales", "sales")


def test_scopes() -> None:
    assert user_scope(ENGINEER, USERS).groups == {"company", "engineering", "user:ethan_park"}
    assert user_scope(SALES, USERS).groups == {"company", "sales", "user:rohan_mehta"}
    assert evaluation_scope(USERS).groups == {
        "company",
        "engineering",
        "sales",
        "user:ethan_park",
        "user:rohan_mehta",
        "evaluation",
    }


@pytest.mark.parametrize(
    "groups",
    [[], ["hidden"], ["company", "hidden"], ["admin"], ["user:"], [""], ["*"], ["Company"]],
)
def test_bad_scopes_are_refused(groups: list[str]) -> None:
    with pytest.raises(AccessError):
        Scope(frozenset(groups))


def test_unknown_or_mismatched_users_get_nothing() -> None:
    for user in (User("1", "stranger", "engineer"), User("1", "sales", "engineer")):
        with pytest.raises(AccessError):
            user_scope(user, USERS)
    wrong = {"engineer": {"id": "x", "groups": ["evaluation"]}}
    with pytest.raises(AccessError):
        user_scope(ENGINEER, wrong)


@pytest.mark.parametrize("kind", ["text", "vector", "hybrid-equal", "hybrid"])
@pytest.mark.parametrize("user", [ENGINEER, SALES])
def test_every_search_stays_inside_the_scope(
    index: MemoryIndex, chunks: list[Chunk], embedder: HashEmbedder, kind: str, user: User
) -> None:
    scope = user_scope(user, USERS)
    for chunk in chunks:
        # Ask for each document by its own text, including the ones this user must not see.
        if kind == "hybrid":
            hits = hybrid(index, scope, chunk.text, embedder.embed(chunk.text))
            assert all(scope.allows(hit.chunk) for hit in hits)
            assert (chunk.key in {hit.chunk.key for hit in hits}) is scope.allows(chunk)
            continue
        query: dict[str, Any] = {}
        if kind != "vector":
            query["text"] = chunk.text
        if kind != "text":
            query["vector"] = embedder.embed(chunk.text)
        hits = search(index, scope, **query)
        assert all(scope.allows(hit.chunk) for hit in hits)
        assert (chunk.key in {hit.chunk.key for hit in hits}) is scope.allows(chunk)


def test_the_second_check_catches_a_broken_filter(
    chunks: list[Chunk], caplog: pytest.LogCaptureFixture
) -> None:
    class Broken:
        def query(self, **_: Any) -> list[SearchHit]:  # noqa: ANN401
            return [SearchHit(chunk, 1.0) for chunk in chunks]

    scope = user_scope(SALES, USERS)
    with caplog.at_level(logging.ERROR):
        hits = search(Broken(), scope, text="x")
    assert {hit.chunk.key for hit in hits} == {c.key for c in chunks if scope.allows(c)}
    hidden = [chunk for chunk in chunks if not scope.allows(chunk)]
    assert len(caplog.records) == len(hidden)
    for chunk in hidden:
        assert chunk.key in caplog.text
        assert chunk.title not in caplog.text


def test_long_queries_are_cut_at_a_word() -> None:
    assert shorten_query("short one") == "short one"
    cut = shorten_query("word " * 500)
    assert len(cut) <= 1024
    assert cut.endswith("word")
    assert len(shorten_query("x" * 3000)) == 1024


def test_only_the_search_code_can_reach_the_index() -> None:
    """A second way to search would be a way around the access filter."""
    for file in (ROOT / "src").rglob("*.py"):
        code, name = file.read_text(), file.relative_to(ROOT / "src" / "rag").as_posix()
        if re.search(r"query_vectors|AmazonS3Vectors|get_vectors", code):
            assert name.startswith("search/"), name
        # The conversations are queried in DynamoDB, by the user ID from the token.
        if re.search(r"\.query\(", code) and name != "api/history.py":
            assert name.startswith("search/"), name
        # Reading by key has no filter, so only `readable` may do it: it checks every chunk.
        assert len(re.findall(r"index\.read\(", code)) == (name == "search/search.py"), name
        if "evaluation_scope" in code:
            assert name.startswith("evals/") or name == "cli.py", name


def hit(key: str) -> SearchHit:
    return SearchHit(Chunk(key, key.partition("#")[0], "t", "x", "jira", "eng", ("company",)), 0.0)


def keys(hits: list[SearchHit]) -> list[str]:
    return [hit.chunk.key for hit in hits]


def test_keyword_search_counts_double() -> None:
    # b: 2/62 + 1/62. a: 2/61. c: 1/61.
    assert keys(merge([hit("a#1"), hit("b#1")], [hit("c#1"), hit("b#1")])) == ["b#1", "a#1", "c#1"]
    assert merge([], []) == []


def test_merge_shows_each_document_by_its_best_chunk_in_each_list() -> None:
    merged = merge([hit("a#1"), hit("a#2"), hit("b#1")], [hit("a#3"), hit("b#1"), hit("b#2")])
    assert keys(merged) == ["a#1", "b#1", "a#3"]


def test_merge_keeps_a_limited_number_of_documents() -> None:
    assert len(merge([hit(f"{n}#1") for n in range(90)], [])) == DOCUMENTS


def test_keep_at_most_two_from_a_document() -> None:
    hits = [hit(key) for key in ("a#1", "a#2", "a#3", "b#1", "c#1")]
    assert [h.chunk.key for h in keep(hits, 4)] == ["a#1", "a#2", "b#1", "c#1"]
    assert [h.chunk.key for h in keep(hits, 1)] == ["a#1"]


def parts(doc_id: str, count: int, group: str = "company") -> list[Chunk]:
    return [
        Chunk(f"{doc_id}#{n:04}", doc_id, "t", f"part {n} {doc_id}", "jira", "eng", (group,))
        for n in range(1, count + 1)
    ]


def test_read_more_of_the_best_documents(embedder: HashEmbedder) -> None:
    documents = {f"d{n}": parts(f"d{n}", 9 if n == 0 else 3) for n in range(8)}
    index = MemoryIndex([c for chunks in documents.values() for c in chunks], embedder)
    found = [SearchHit(chunks[1], 1.0) for chunks in documents.values()]
    scope = Scope(frozenset({"company"}))
    read = [h.chunk for h in read_more(index, scope, embedder.embed("part 7"), found, 100)]
    # The long document gives its found chunk and the closest others, in its own order.
    long = [chunk.key for chunk in read if chunk.doc_id == "d0"]
    assert len(long) == FULL_CHUNKS and long == sorted(long)
    assert {"d0#0002", "d0#0007"} <= set(long)
    assert [c.key for c in read if c.doc_id == "d1"] == ["d1#0001", "d1#0002", "d1#0003"]
    # Documents after the best ones give only the chunk that was found.
    assert [c.key for c in read[-3:]] == ["d5#0002", "d6#0002", "d7#0002"]
    assert list(dict.fromkeys(c.doc_id for c in read)) == list(documents)
    assert len(read_more(index, scope, embedder.embed("part 7"), found, 20)) == 20
    assert read_more(index, scope, embedder.embed("x"), []) == []
    assert FULL_DOCUMENTS == 5


def test_the_documents_of_earlier_answers_are_read_first(embedder: HashEmbedder) -> None:
    documents = {f"d{n}": parts(f"d{n}", 3) for n in range(8)}
    documents["secret"] = parts("secret", 3, "sales")
    index = MemoryIndex([c for chunks in documents.values() for c in chunks], embedder)
    found = [SearchHit(chunks[1], 1.0) for chunks in documents.values()][:7]
    scope, vector = Scope(frozenset({"company"})), embedder.embed("part 3")

    def read(*earlier: str) -> list[str]:
        hits = read_more(index, scope, vector, found, earlier=earlier)
        return [hit.chunk.key for hit in hits]

    # One that was found low, and one that wasn't found at all. Both give all their chunks.
    assert read("d6", "d7")[:6] == [f"d{n}#{part:04}" for n in (6, 7) for part in (1, 2, 3)]
    # The best search results still come right after, and nothing is read twice.
    assert read("d6", "d7")[6:9] == ["d0#0001", "d0#0002", "d0#0003"]
    assert len(set(read("d6", "d7"))) == len(read("d6", "d7"))
    assert "d5#0001" not in read("d6", "d7", "d5")  # Only two earlier documents count.
    # Access may have changed since that answer.
    assert not any(key.startswith("secret") for key in read("secret", "gone"))


def test_read_more_stays_inside_the_scope(embedder: HashEmbedder) -> None:
    """Some chunks of a found document could have other groups after a partial re-sync."""
    mixed = [*parts("d", 1), *parts("d", 4, "engineering")[1:]]
    index, scope = MemoryIndex(mixed, embedder), Scope(frozenset({"company", "sales"}))
    read = read_more(index, scope, embedder.embed("part 2"), [SearchHit(mixed[0], 1.0)])
    assert [hit.chunk.key for hit in read] == ["d#0001"]


def test_asking_for_documents_never_widens_the_access(
    index: MemoryIndex, chunks: list[Chunk], embedder: HashEmbedder
) -> None:
    scope = user_scope(SALES, USERS)
    for chunk in chunks:
        hits = search(index, scope, vector=embedder.embed(chunk.text), documents=[chunk.doc_id])
        assert (chunk.key in keys(hits)) is scope.allows(chunk)
        assert all(hit.chunk.doc_id == chunk.doc_id for hit in hits)
