"""A user's conversations, kept for a week.

An old answer is only shown or used while its user may still read every chunk behind it, and none
of them changed.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol

from rag.search.access import Scope
from rag.search.interface import SearchIndex
from rag.search.search import readable

KEEP = timedelta(days=7)
MOST = 50
"""Only the last turns of a very long conversation are read."""


@dataclass(frozen=True)
class SavedTurn:
    question: str
    """As typed."""
    searched: str
    """The same, or rewritten with the help of earlier turns."""
    answer: str
    cited: Sequence[str]
    """The documents behind the answer."""
    seen: Mapping[str, str]
    """Fingerprint by key of every chunk the model saw, and of those behind the turns it used."""


class History(Protocol):
    def add(self, user_id: str, conversation_id: str, turn: SavedTurn) -> None: ...

    def read(self, user_id: str, conversation_id: str) -> list[SavedTurn]:
        """Oldest first. Empty if this user has no such conversation."""
        ...


class TableHistory:
    def __init__(self, client: Any, table: str) -> None:  # noqa: ANN401
        self._client, self._table = client, table

    def add(self, user_id: str, conversation_id: str, turn: SavedTurn) -> None:
        now = datetime.now(UTC)
        item = {
            "pk": {"S": f"USER#{user_id}"},
            "sk": {"S": f"CONV#{conversation_id}#{now.isoformat(timespec='microseconds')}"},
            "question": {"S": turn.question},
            "searched": {"S": turn.searched},
            "answer": {"S": turn.answer},
            "cited": {"L": [{"S": doc_id} for doc_id in turn.cited]},
            "seen": {"M": {key: {"S": text} for key, text in turn.seen.items()}},
            "expires_at": {"N": str(int((now + KEEP).timestamp()))},
        }
        self._client.put_item(TableName=self._table, Item=item)

    def read(self, user_id: str, conversation_id: str) -> list[SavedTurn]:
        # The user ID comes from the token, so nobody can read another user's conversation.
        page = self._client.query(
            TableName=self._table,
            KeyConditionExpression="pk = :user AND begins_with(sk, :conversation)",
            ExpressionAttributeValues={
                ":user": {"S": f"USER#{user_id}"},
                ":conversation": {"S": f"CONV#{conversation_id}#"},
            },
            ScanIndexForward=False,
            Limit=MOST,
            ConsistentRead=True,
        )
        now = datetime.now(UTC).timestamp()
        return [
            SavedTurn(
                item["question"]["S"],
                item["searched"]["S"],
                item["answer"]["S"],
                [doc_id["S"] for doc_id in item["cited"]["L"]],
                {key: text["S"] for key, text in item["seen"]["M"].items()},
            )
            for item in reversed(page["Items"])
            if int(item["expires_at"]["N"]) > now
        ]


def still_fine(index: SearchIndex, scope: Scope, turns: Sequence[SavedTurn]) -> list[bool]:
    """For each turn, whether its answer may still be shown and used."""
    today = readable(index, scope, sorted({key for turn in turns for key in turn.seen}))
    return [all(today.get(key) == text for key, text in turn.seen.items()) for turn in turns]
