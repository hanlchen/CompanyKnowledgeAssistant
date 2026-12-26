"""Saving, rating and caching answers on the real table, with made-up users."""

from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import boto3

from rag.api.answers import Saved, TableAnswers
from rag.api.cache import TableReplies


def test_only_the_reader_can_rate_an_answer(aws: boto3.Session) -> None:
    client, user = aws.client("dynamodb"), f"test-{uuid4()}"
    answers = TableAnswers(client, "rag")
    answers.save(user, "t_1", Saved(None, ["d#0001"], Decimal("0.003"), 2.1))
    key = {"pk": {"S": f"USER#{user}"}, "sk": {"S": "ANSWER#t_1"}}
    for helpful, stored in (
        (True, {"BOOL": True}),
        (False, {"BOOL": False}),
        (None, {"NULL": True}),
    ):
        assert answers.rate(user, "t_1", helpful)
        assert client.get_item(TableName="rag", Key=key)["Item"]["helpful"] == stored
    assert not answers.rate(f"{user}-other", "t_1", True)
    assert not answers.rate(user, "t_2", True)
    item = client.get_item(TableName="rag", Key=key)["Item"]
    assert item["usd"] == {"N": "0.003"} and item["seconds"] == {"N": "2.1"}
    client.delete_item(TableName="rag", Key=key)


def test_the_cache_forgets_after_its_time(aws: boto3.Session) -> None:
    client, key = aws.client("dynamodb"), f"test-{uuid4()}"
    fresh, old = TableReplies(client, "rag"), TableReplies(client, "rag", timedelta(seconds=-1))
    assert fresh.get(key) is None
    fresh.put(key, "answer")
    assert fresh.get(key) == "answer"
    old.put(key, "answer")
    assert fresh.get(key) is None
    client.delete_item(TableName="rag", Key={"pk": {"S": f"CACHE#{key}"}, "sk": {"S": "REPLY"}})
