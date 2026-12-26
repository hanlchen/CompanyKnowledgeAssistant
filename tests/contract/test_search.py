"""How S3 Vectors really behaves, with five made-up items that are deleted afterwards."""

from collections.abc import Iterator
from typing import Any

import boto3
import pytest
from botocore.exceptions import ClientError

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
