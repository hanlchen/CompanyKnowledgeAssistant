from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from fakes import HashEmbedder, matches

from rag.evals.search_run import run
from rag.index.embed import VectorStore
from rag.index.load import Manifest, differences, estimate, load
from rag.models.spending import Allowance, SpendingError
from rag.search.access import Scope
from rag.search.interface import Chunk
from rag.search.s3_vectors import S3VectorsIndex

PRICE = Decimal("0.20")


class FakeS3Vectors:
    """Stands in for the boto3 client."""

    def __init__(self, fail_after: int = 10**6) -> None:
        self.stored: dict[str, dict[str, Any]] = {}
        self.written = 0
        self._left = fail_after

    def put_vectors(self, *, vectors: list[dict[str, Any]], **_: str) -> None:
        if self._left == 0:
            raise ConnectionError
        self._left -= 1
        self.written += len(vectors)
        self.stored |= {vector["key"]: vector for vector in vectors}

    def list_vectors(
        self,
        *,
        segmentCount: int,  # noqa: N803
        segmentIndex: int,  # noqa: N803
        nextToken: str = "0",  # noqa: N803, S107
        **_: Any,  # noqa: ANN401
    ) -> dict[str, Any]:
        part, start = list(self.stored.values())[segmentIndex::segmentCount], int(nextToken)
        page = part[start : start + 2]
        more = {"nextToken": str(start + 2)} if start + 2 < len(part) else {}
        return {"vectors": page, **more}

    def query_vectors(self, **query: Any) -> dict[str, Any]:  # noqa: ANN401
        found = []
        for vector in self.stored.values():
            fields = {
                name: tuple(value) if isinstance(value, list) else value
                for name, value in vector["metadata"].items()
            }
            if matches(query["filter"], fields):
                scores = {"bm25Scores": [{"score": 1.5}], "fused": 0.03}
                found.append(
                    {
                        **vector,
                        "metadata": dict(vector["metadata"]),
                        "scores": scores,
                        "distance": 0.25,
                    }
                )
        return {"vectors": found[: query["topK"]]}


@pytest.fixture
def store(tmp_path: Path, chunks: list[Chunk]) -> VectorStore:
    store = VectorStore(tmp_path / "v.sqlite")
    for chunk in chunks:
        store.save(chunk.text, HashEmbedder().embed(chunk.text))
    return store


def do_load(
    chunks: list[Chunk],
    store: VectorStore,
    client: FakeS3Vectors,
    folder: Path,
    limit: str = "1",
) -> bool:
    manifest = Manifest(folder / "m.sqlite", "docs-v1")
    allowance = Allowance(Decimal(limit))
    return load(chunks, store, manifest, client, "b", "docs-v1", allowance, PRICE, lambda _: None)


def test_load_once_and_only_changes_after_that(
    chunks: list[Chunk], store: VectorStore, tmp_path: Path
) -> None:
    client = FakeS3Vectors()
    assert do_load(chunks, store, client, tmp_path)
    assert do_load(chunks, store, client, tmp_path)
    assert client.written == len(chunks)
    changed = [Chunk(**{**vars(chunks[0]), "allowed_groups": ("sales",)}), *chunks[1:]]
    assert do_load(changed, store, client, tmp_path)
    assert client.written == len(chunks) + 1


def test_a_stopped_load_continues(
    chunks: list[Chunk], store: VectorStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("rag.index.load.BATCH", 5)
    client = FakeS3Vectors(fail_after=2)
    with pytest.raises(ConnectionError):
        do_load(chunks, store, client, tmp_path)
    client._left = 100
    assert do_load(chunks, store, client, tmp_path)
    assert client.written == len(chunks)


def test_no_writing_past_the_allowance(
    chunks: list[Chunk], store: VectorStore, tmp_path: Path
) -> None:
    client = FakeS3Vectors()
    with pytest.raises(SpendingError):
        do_load(chunks, store, client, tmp_path, limit="0.000001")
    assert client.written == 0
    assert estimate(chunks, PRICE) >= Decimal("0.0001")


def test_differences(chunks: list[Chunk], store: VectorStore, tmp_path: Path) -> None:
    client = FakeS3Vectors()
    do_load(chunks, store, client, tmp_path)
    client.stored[chunks[0].key]["key"] = "old#0001"
    client.stored[chunks[1].key]["metadata"]["allowed_groups"] = ["company", "hidden"]
    assert differences(client, "b", "docs-v1", chunks) == {
        "missing": 1,
        "unexpected": 1,
        "wrong access": 1,
    }


def test_real_adapter_filters_and_returns_whole_chunks(
    chunks: list[Chunk], store: VectorStore, tmp_path: Path
) -> None:
    client = FakeS3Vectors()
    do_load(chunks, store, client, tmp_path)
    index, scope = S3VectorsIndex(client, "b", "docs-v1"), Scope(frozenset({"sales"}))
    hits = index.query(where=scope.filter(), text="x")
    assert [hit.chunk for hit in hits] == [chunk for chunk in chunks if scope.allows(chunk)]
    assert hits[0].score == 1.5
    assert index.query(where=scope.filter(), text="x", vector=[1.0])[0].score == 0.03
    near = index.query(where=scope.filter(), vector=[1.0])
    assert near[0].score == 0.75
    assert [hit.chunk for hit in near] == [hit.chunk for hit in hits]
    with pytest.raises(ValueError, match="both"):
        index.query(where=scope.filter())
    with pytest.raises(ValueError, match="filter"):
        index.query(where={}, text="x")
    with pytest.raises(ValueError, match="100"):
        index.query(where=scope.filter(), text="x", limit=101)

    first = hits[0].chunk.doc_id
    questions = [
        {"question_id": f"q{n}", "question_type": "t", "question": "x", "expected_doc_ids": [first]}
        for n in range(3)
    ]
    result = run(index, scope, questions)
    assert result["all"]["top_1"] == 1
    assert set(result["search_seconds"]) == {"median", "p95", "slowest"}
    assert result["kept_chunks"]["8"]["right_documents"] == 1
