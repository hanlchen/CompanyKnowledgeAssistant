"""How much one user may ask, and how much the app may spend in a day."""

from collections import defaultdict, deque
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from threading import Lock
from time import monotonic
from typing import Any, Protocol

from botocore.exceptions import ClientError

A_MINUTE = 10
A_DAY = 100
DOLLARS_A_DAY = Decimal("0.50")
MOST = Decimal("0.03")
"""Set aside for a question before it is asked. The highest possible cost of one is lower."""


class LimitError(Exception):
    """This user, or the whole app, has reached a limit."""


class Limits(Protocol):
    def take(self, user_id: str) -> None:
        """Use one question. Raises LimitError."""
        ...

    def settle(self, dollars: Decimal) -> None:
        """Replace the amount set aside for one question by its real cost."""
        ...


class MinuteLimit:
    """Kept in memory, which is enough for one API process."""

    def __init__(self, most: int = A_MINUTE, clock: Callable[[], float] = monotonic) -> None:
        self._most, self._clock, self._lock = most, clock, Lock()
        self._times: dict[str, deque[float]] = defaultdict(deque)

    def take(self, user_id: str) -> None:
        with self._lock:
            now, times = self._clock(), self._times[user_id]
            while times and now - times[0] >= 60:
                times.popleft()
            if len(times) >= self._most:
                raise LimitError("Questions a minute")
            times.append(now)


def _micros(dollars: Decimal) -> int:
    return int(dollars * 1_000_000)


class TableLimits:
    """Daily limits in DynamoDB. The check and the change are one step, so two requests can't both
    take the last place."""

    def __init__(
        self,
        client: Any,  # noqa: ANN401
        table: str,
        a_day: int = A_DAY,
        dollars_a_day: Decimal = DOLLARS_A_DAY,
        app: str = "APP",
    ) -> None:
        self._client, self._table, self._app = client, table, app
        self._a_day, self._dollars = a_day, _micros(dollars_a_day)

    def take(self, user_id: str) -> None:
        today = datetime.now(UTC)
        self._add(f"USER#{user_id}", f"LIMIT#{today:%Y-%m-%d}", 1, self._a_day, 2)
        self._add(self._app, f"SPEND#{today:%Y-%m-%d}", _micros(MOST), self._dollars, 30)

    def settle(self, dollars: Decimal) -> None:
        change = _micros(dollars) - _micros(MOST)
        self._add(self._app, f"SPEND#{datetime.now(UTC):%Y-%m-%d}", change, None, 30)

    def _add(self, pk: str, sk: str, amount: int, most: int | None, keep_days: int) -> None:
        values = {
            ":amount": {"N": str(amount)},
            ":expires": {
                "N": str(int((datetime.now(UTC) + timedelta(days=keep_days)).timestamp()))
            },
        }
        condition = {}
        if most is not None:
            if amount > most:
                raise LimitError(sk.partition("#")[0])
            values[":room"] = {"N": str(most - amount)}
            condition["ConditionExpression"] = "attribute_not_exists(used) OR used <= :room"
        try:
            self._client.update_item(
                TableName=self._table,
                Key={"pk": {"S": pk}, "sk": {"S": sk}},
                UpdateExpression="ADD used :amount SET expires_at = :expires",
                ExpressionAttributeValues=values,
                **condition,
            )
        except ClientError as error:
            if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
                raise LimitError(sk.partition("#")[0]) from None
            raise
