"""How S3 Vectors really behaves, with five made-up items that are deleted afterwards."""

from collections.abc import Iterator
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any

import boto3
import pytest
from botocore.exceptions import ClientError
from fakes import HashEmbedder

from rag.index.embed import VectorStore
from rag.index.load import Manifest, listed, load
from rag.index.sync import compare, remove
from rag.models.spending import Allowance
from rag.search.access import Scope
from rag.search.interface import Chunk
from rag.search.s3_vectors import S3VectorsIndex

INDEX = {"vectorBucketName": "rag-vectors", "indexName": "contract-test"}
ITEMS = {
    "company": ("Holiday rota for the cache team", ["company"]),
    "engineering": ("Ticket ENG-4824: the cache was running out of memory", ["engineering"]),
    "similar-id": ("Ticket ENG-4825: the cache returned 4824 old rows", ["engineering"]),
    "two-groups": ("Cache notes shared by two people", ["user:ethan_park", "user:rohan_mehta"]),
    "hidden": ("Secret cache budget for ENG-4824", ["hidden"]),
}
KINDS = ["text", "vector", "hybrid"]

pytestmark = pytest.mark.usefixtures("one_session_at_a_time")


def vector(position: int) -> dict[str, list[float]]:
    """All items are close to each other, so a vector search finds every one of them."""
    values = [1.0] + [0.0] * 1023
    values[position] += 0.1
    return {"float32": values}


def item(key: str, text: str, groups: list[str]) -> dict[str, Any]:
    metadata = {"text": text, "title": key, "allowed_groups": groups, "doc_id": key}
    return {"key": key, "data": vector(len(key)), "metadata": metadata}


def any_of(*groups: str) -> dict[str, Any]:
    return {"$or": [{"allowed_groups": {"$eq": group}} for group in groups]}


@pytest.fixture(scope="module")
def client(aws: boto3.Session) -> Any:  # noqa: ANN401
    return aws.client("s3vectors")


@pytest.fixture(autouse=True)
def items(client: Any) -> Iterator[None]:  # noqa: ANN401
    vectors = [item(key, *value) for key, value in ITEMS.items()]
    client.put_vectors(**INDEX, vectors=vectors)
    yield
    client.delete_vectors(**INDEX, keys=list(ITEMS))
    assert client.list_vectors(**INDEX)["vectors"] == []


def search(
    client: Any,  # noqa: ANN401
    kind: str,
    where: dict[str, Any] | None = None,
    text: str = "cache",
) -> list[str]:
    query: dict[str, Any] = {"topK": 10}
    if kind != "vector":
        query["queryTexts"] = [{"text": text, "metadataKey": "text"}]
    if kind != "text":
        query["queryVector"] = vector(1)
    if where is not None:
        query["filter"] = where
    return [hit["key"] for hit in client.query_vectors(**INDEX, **query)["vectors"]]


def test_the_index_is_as_designed(client: Any) -> None:  # noqa: ANN401
    index = client.get_index(**INDEX)["index"]
    print(index)
    assert (index["dimension"], index["distanceMetric"]) == (1024, "cosine")
    metadata = index["metadataConfiguration"]
    assert set(metadata["nonFilterableMetadataKeys"]) == {"text", "title"}
    assert metadata["textSearchConfigurations"][0]["metadataKey"] == "text"


@pytest.mark.parametrize("kind", KINDS)
def test_the_access_filter(client: Any, kind: str) -> None:  # noqa: ANN401
    # Without a filter everything matches, so what is missing below is missing due to the filter.
    assert set(search(client, kind)) == set(ITEMS)
    sales = any_of("company", "sales", "user:rohan_mehta")
    assert set(search(client, kind, sales)) == {"company", "two-groups"}
    engineer = any_of("company", "engineering", "user:ethan_park")
    assert set(search(client, kind, engineer)) == set(ITEMS) - {"hidden"}
    assert search(client, kind, any_of("nobody")) == []


@pytest.mark.parametrize("kind", KINDS)
def test_group_names_must_match_exactly(client: Any, kind: str) -> None:  # noqa: ANN401
    for group in ("engineer", "Engineering", "user:ethan", "user:ethan_park2", "*"):
        assert search(client, kind, any_of(group)) == [], group


@pytest.mark.parametrize("kind", KINDS)
def test_an_empty_filter_never_returns_everything(client: Any, kind: str) -> None:  # noqa: ANN401
    with pytest.raises(ClientError, match="ValidationException"):
        search(client, kind, {"$or": []})


@pytest.mark.parametrize("kind", KINDS)
def test_deletes_and_access_changes_show_at_once(client: Any, kind: str) -> None:  # noqa: ANN401
    company = any_of("company")
    assert search(client, kind, company) == ["company"]
    client.delete_vectors(**INDEX, keys=["company"])
    assert search(client, kind, company) == []
    client.put_vectors(**INDEX, vectors=[item("company", ITEMS["company"][0], ["hidden"])])
    assert search(client, kind, company) == []
    client.put_vectors(**INDEX, vectors=[item("company", ITEMS["company"][0], ["company"])])
    assert search(client, kind, company) == ["company"]
    # Overwriting without deleting first.
    client.put_vectors(**INDEX, vectors=[item("company", ITEMS["company"][0], ["hidden"])])
    assert search(client, kind, company) == []


def test_ids_are_found_by_keyword(client: Any) -> None:  # noqa: ANN401
    engineering = any_of("engineering")
    assert search(client, "text", engineering, "ENG-4824")[0] == "engineering"
    assert search(client, "text", engineering, "eng-4825")[0] == "similar-id"


def test_word_forms_match(client: Any) -> None:  # noqa: ANN401
    assert search(client, "text", any_of("engineering"), "run") == ["engineering"]


def test_after_a_re_sync_a_user_who_lost_a_document_cannot_find_it(
    client: Any,  # noqa: ANN401
    tmp_path: Path,
) -> None:
    bucket, name = INDEX["vectorBucketName"], INDEX["indexName"]
    others = {key for key in listed(client, bucket, name)}
    embedder = HashEmbedder(1024)
    store, manifest = VectorStore(tmp_path / "v.sqlite"), Manifest(tmp_path / "m.sqlite", name)
    scopes = {g: Scope(frozenset({g})) for g in ("sales", "engineering")}
    first = [
        Chunk(f"sync-{n}#0001", f"sync-{n}", "t", f"t\nzebra {n}", "slack", "c", ("sales",))
        for n in range(3)
    ]
    second = [replace(first[0], allowed_groups=("engineering",)), first[1]]

    def step(chunks: list[Chunk]) -> dict[str, set[str]]:
        found = {k: v for k, v in listed(client, bucket, name).items() if k not in others}
        changes = compare(chunks, found)
        remove(changes.lost, manifest, client, bucket, name)
        for chunk in chunks:
            store.save(chunk.text, embedder.embed(chunk.text))
        allowance, price = Allowance(Decimal("0.01")), Decimal("0.20")
        parts = (store, manifest, client, bucket, name, allowance, price, lambda _: None)
        load(chunks, *parts)
        index = S3VectorsIndex(client, bucket, name)
        vector = embedder.embed("zebra")
        return {
            group: {
                hit.chunk.doc_id
                for hits in (
                    index.query(where=scope.filter(documents), text="zebra"),
                    index.query(where=scope.filter(documents), vector=vector),
                )
                for hit in hits
            }
            for group, scope in scopes.items()
        }

    documents = [chunk.doc_id for chunk in first]
    try:
        assert step(first) == {"sales": {"sync-0", "sync-1", "sync-2"}, "engineering": set()}
        assert step(second) == {"sales": {"sync-1"}, "engineering": {"sync-0"}}
    finally:
        client.delete_vectors(**INDEX, keys=[chunk.key for chunk in first])
