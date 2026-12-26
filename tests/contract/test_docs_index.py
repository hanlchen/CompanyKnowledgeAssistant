"""The hardest leak test we can make: search the real index for each barred document with its
own title and its own vector, and with only AWS's filter, not our second check."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random

import boto3
import pytest

from rag.api.login import User
from rag.data.chunk import split
from rag.data.normalize import Document
from rag.evals.chunk_test import load_documents
from rag.evals.scope import evaluation_scope
from rag.index.embed import VectorStore
from rag.search.access import Scope, load_users, user_scope
from rag.search.s3_vectors import S3VectorsIndex
from rag.search.search import DEPTH

DATA = Path("data")
USERS = load_users(Path("config"))
SCOPES = {
    "engineer": user_scope(User("1", "engineer", "engineer"), USERS),
    "sales": user_scope(User("2", "sales", "sales"), USERS),
    "evaluation": evaluation_scope(USERS),
}

pytestmark = pytest.mark.skipif(
    not (DATA / "vectors.sqlite").exists(), reason="Needs the built and embedded data"
)


@pytest.fixture(scope="module")
def documents() -> dict[str, Document]:
    return {document.doc_id: document for document in load_documents(DATA / "documents.jsonl")}


@pytest.mark.parametrize("kind", ["keyword", "vector", "hybrid"])
@pytest.mark.parametrize("name", list(SCOPES))
def test_barred_documents_never_come_back(
    aws: boto3.Session, documents: dict[str, Document], name: str, kind: str
) -> None:
    scope: Scope = SCOPES[name]
    barred = [d for d in documents.values() if scope.groups.isdisjoint(d.allowed_groups)]
    index = S3VectorsIndex(aws.client("s3vectors"), "rag-vectors", "docs-v1")
    store = VectorStore(DATA / "vectors.sqlite")

    def ask(document: Document) -> tuple[int, list[str]]:
        chunk, _ = split(document, 500)[0]
        hits = index.query(
            where=scope.filter(),
            text=None if kind == "vector" else document.title[:1000],
            vector=None if kind == "keyword" else store.get(chunk.text).tolist(),
            limit=DEPTH,
        )
        return len(hits), [
            hit.chunk.key
            for hit in hits
            if scope.groups.isdisjoint(documents[hit.chunk.doc_id].allowed_groups)
        ]

    with ThreadPoolExecutor(8) as pool:
        found = list(pool.map(ask, Random(1).sample(barred, 60)))  # noqa: S311
    assert [leaks for _, leaks in found if leaks] == []
    # A keyword search may find nothing at all. Most must find something, or this proves nothing.
    assert sum(count > 0 for count, _ in found) >= 50


@pytest.mark.parametrize("name", list(SCOPES))
def test_asking_for_a_barred_document_by_id_gives_nothing(
    aws: boto3.Session, documents: dict[str, Document], name: str
) -> None:
    """`read_more` asks for documents by ID. The access filter must still hold."""
    scope: Scope = SCOPES[name]
    index = S3VectorsIndex(aws.client("s3vectors"), "rag-vectors", "docs-v1")
    store = VectorStore(DATA / "vectors.sqlite")

    def ask(document: Document) -> int:
        chunk, _ = split(document, 500)[0]
        where = scope.filter([document.doc_id])
        return len(index.query(where=where, vector=store.get(chunk.text).tolist(), limit=DEPTH))

    barred = [d for d in documents.values() if scope.groups.isdisjoint(d.allowed_groups)]
    allowed = [d for d in documents.values() if not scope.groups.isdisjoint(d.allowed_groups)]
    with ThreadPoolExecutor(8) as pool:
        assert set(pool.map(ask, Random(2).sample(barred, 60))) == {0}  # noqa: S311
        some = Random(2).sample(allowed, 60)  # noqa: S311
        # An allowed document comes back whole, or this proves nothing.
        assert list(pool.map(ask, some)) == [len(split(d, 500)) for d in some]
