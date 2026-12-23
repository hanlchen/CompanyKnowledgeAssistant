"""The rag-dev role can use the project's table, and nothing outside the project."""

import hashlib
from collections.abc import Callable
from typing import Any

import boto3
import pytest
from botocore.exceptions import ClientError


def assert_refused(call: Callable[[], Any]) -> None:
    with pytest.raises(ClientError) as caught:
        call()
    assert caught.value.response["Error"]["Code"] in {"AccessDenied", "AccessDeniedException"}


def test_the_table_works(aws: boto3.Session) -> None:
    table = aws.resource("dynamodb").Table("rag")
    key = {"pk": "CONTRACT", "sk": "TEST"}
    table.put_item(Item=key | {"value": "x"})
    assert table.get_item(Key=key, ConsistentRead=True)["Item"]["value"] == "x"
    table.delete_item(Key=key)
    assert "Item" not in table.get_item(Key=key, ConsistentRead=True)


def test_other_storage_is_refused(aws: boto3.Session) -> None:
    account = aws.client("sts").get_caller_identity()["Account"]
    state = f"rag-state-{hashlib.sha256(account.encode()).hexdigest()[:8]}"
    s3 = aws.client("s3")
    assert_refused(lambda: s3.list_objects_v2(Bucket=state))
    assert_refused(lambda: s3.get_object(Bucket=state, Key="base.tfstate"))
    assert_refused(s3.list_buckets)


def test_changing_the_project_is_refused(aws: boto3.Session) -> None:
    vectors = aws.client("s3vectors")
    assert_refused(vectors.list_vector_buckets)
    assert_refused(
        lambda: vectors.create_index(
            vectorBucketName="rag-vectors",
            indexName="not-allowed",
            dataType="float32",
            dimension=2,
            distanceMetric="cosine",
        )
    )
    assert_refused(aws.client("iam").list_roles)
    assert_refused(lambda: aws.client("dynamodb").scan(TableName="rag"))
