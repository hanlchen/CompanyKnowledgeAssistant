"""How much one user may ask, and how much the app may spend in a day."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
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


def _micros(dollars: Decimal) -> int:
    return int(dollars * 1_000_000)


class TableLimits:
    """Limits in DynamoDB, so that several API servers share them.

    The check and the change are one step, so two requests can't both take the last place.
    """

    def __init__(
        self,
        client: Any,  # noqa: ANN401
        table: str,
        a_day: int = A_DAY,
        a_minute: int = A_MINUTE,
        dollars_a_day: Decimal = DOLLARS_A_DAY,
        app: str = "APP",
    ) -> None:
        self._client, self._table, self._app = client, table, app
        self._a_minute = a_minute
        self._a_day, self._dollars = a_day, _micros(dollars_a_day)

    def take(self, user_id: str) -> None:
        today, user = datetime.now(UTC), f"USER#{user_id}"
        # Counted per clock minute.
        self._add(user, f"MINUTE#{today:%Y-%m-%dT%H:%M}", 1, self._a_minute, 1)
        self._add(user, f"LIMIT#{today:%Y-%m-%d}", 1, self._a_day, 2)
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
