"""Saving, rating and caching answers on the real table, with made-up users."""

from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import boto3

from rag.api.answers import Saved, TableAnswers
from rag.api.cache import TableReplies
from rag.api.history import SavedTurn, TableHistory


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


def test_a_conversation_belongs_to_one_user(aws: boto3.Session) -> None:
    client, user = aws.client("dynamodb"), f"test-{uuid4()}"
    history = TableHistory(client, "rag")
    turns = [
        SavedTurn(f"q{n}", f"s{n}", "a", ["d"], {"d#0001": "f"} if n else {}) for n in range(3)
    ]
    for turn in turns:
        history.add(user, "c_1", turn)
    history.add(user, "c_12", turns[0])
    assert history.read(user, "c_1") == turns
    assert history.read(f"{user}-other", "c_1") == []
    items = client.query(
        TableName="rag",
        KeyConditionExpression="pk = :user",
        ExpressionAttributeValues={":user": {"S": f"USER#{user}"}},
    )["Items"]
    assert len(items) == 4
    for item in items:
        client.delete_item(TableName="rag", Key={"pk": item["pk"], "sk": item["sk"]})
