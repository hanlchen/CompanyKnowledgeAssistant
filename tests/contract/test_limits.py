"""The daily limits on the real table. Every run uses its own made-up user."""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from uuid import uuid4

import boto3
import pytest

from rag.api.limits import MOST, LimitError, TableLimits


def allowed(limits: TableLimits, user: str) -> bool:
    try:
        limits.take(user)
    except LimitError:
        return False
    return True


def test_requests_at_the_same_time_cannot_pass_the_limit(aws: boto3.Session) -> None:
    client, name = aws.client("dynamodb"), f"test-{uuid4()}"
    limits = TableLimits(client, "rag", a_day=5, a_minute=99, dollars_a_day=Decimal(100), app=name)
    with ThreadPoolExecutor(12) as pool:
        assert sum(pool.map(lambda _: allowed(limits, name), range(12))) == 5


def test_the_app_stops_at_its_daily_budget(aws: boto3.Session) -> None:
    client, name = aws.client("dynamodb"), f"test-{uuid4()}"
    limits = TableLimits(client, "rag", dollars_a_day=MOST * 2, app=name)
    assert [allowed(limits, f"{name}-{n}") for n in range(3)] == [True, True, False]
    limits.settle(Decimal("0.003"))  # The first question cost less than was set aside.
    assert not allowed(limits, name)
    limits.settle(Decimal(0))
    assert allowed(limits, name)


@pytest.mark.parametrize("most", [0, 1])
def test_a_limit_is_exact(aws: boto3.Session, most: int) -> None:
    name = f"test-{uuid4()}"
    limits = TableLimits(aws.client("dynamodb"), "rag", a_day=most, app=name)
    assert [allowed(limits, name) for _ in range(2)].count(True) == most


def test_the_minute_limit_is_shared_by_servers_but_not_by_users(aws: boto3.Session) -> None:
    name = f"test-{uuid4()}"
    servers = [
        TableLimits(aws.client("dynamodb"), "rag", dollars_a_day=Decimal(100), a_minute=3, app=name)
        for _ in range(2)
    ]
    # If a new minute starts halfway, the second round is inside one minute.
    rounds = [sum(allowed(servers[n % 2], name) for n in range(8)) for _ in range(2)]
    assert 0 in rounds or sum(rounds) == 6
    assert allowed(servers[0], f"{name}-other")
