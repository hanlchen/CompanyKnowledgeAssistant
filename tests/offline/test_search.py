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
from rag.search.search import DOCUMENTS, hybrid, keep, merge, search, shorten_query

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
        if re.search(r"query_vectors|AmazonS3Vectors|get_vectors|\.query\(", code):
            assert name.startswith("search/"), name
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
