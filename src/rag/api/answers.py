"""Remembers each answer for a week, without its text, so that its reader can rate it."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any, Protocol

from botocore.exceptions import ClientError

KEEP = timedelta(days=7)


@dataclass(frozen=True)
class Saved:
    refused: str | None
    cited: Sequence[str]
    """Chunk keys."""
    usd: Decimal
    seconds: float


class Answers(Protocol):
    def save(self, user_id: str, trace_id: str, answer: Saved) -> None: ...

    def rate(self, user_id: str, trace_id: str, helpful: bool | None) -> bool:
        """None takes a rating back. False if this user has no such answer."""
        ...


class TableAnswers:
    def __init__(self, client: Any, table: str) -> None:  # noqa: ANN401
        self._client, self._table = client, table

    @staticmethod
    def _key(user_id: str, trace_id: str) -> dict[str, Any]:
        # The user ID comes from the token, so nobody can reach another user's answer.
        return {"pk": {"S": f"USER#{user_id}"}, "sk": {"S": f"ANSWER#{trace_id}"}}

    def save(self, user_id: str, trace_id: str, answer: Saved) -> None:
        item = self._key(user_id, trace_id) | {
            "refused": {"S": answer.refused} if answer.refused else {"NULL": True},
            "cited": {"L": [{"S": key} for key in answer.cited]},
            "usd": {"N": f"{answer.usd:.6f}"},
            "seconds": {"N": f"{answer.seconds:.3f}"},
            "expires_at": {"N": str(int((datetime.now(UTC) + KEEP).timestamp()))},
        }
        self._client.put_item(TableName=self._table, Item=item)

    def rate(self, user_id: str, trace_id: str, helpful: bool | None) -> bool:
        try:
            self._client.update_item(
                TableName=self._table,
                Key=self._key(user_id, trace_id),
                UpdateExpression="SET helpful = :helpful",
                ConditionExpression="attribute_exists(pk)",
                ExpressionAttributeValues={
                    ":helpful": {"NULL": True} if helpful is None else {"BOOL": helpful}
                },
            )
        except ClientError as error:
            if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
                return False
            raise
        return True
