"""Reuses a model's reply when it would be given exactly the same text again.

The key is a fingerprint of the whole prompt: the question and every passage the user may read. So
a changed, deleted, new or barred document gives another key, and the old reply is never found. The
search and the access check run every time, before this. Refusals and broken replies aren't kept.
"""

import json
import logging
from collections.abc import Callable, Mapping
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Any, Protocol

from pydantic import ValidationError

from rag import logs
from rag.answer.format import Answer
from rag.models.interface import ChatModel, ModelReply

log = logging.getLogger("rag.api")
KEEP = timedelta(days=1)


class Replies(Protocol):
    def get(self, key: str) -> str | None: ...

    def put(self, key: str, text: str) -> None: ...


class TableReplies:
    def __init__(self, client: Any, table: str, keep: timedelta = KEEP) -> None:  # noqa: ANN401
        self._client, self._table, self._keep = client, table, keep

    @staticmethod
    def _key(key: str) -> dict[str, Any]:
        return {"pk": {"S": f"CACHE#{key}"}, "sk": {"S": "REPLY"}}

    def get(self, key: str) -> str | None:
        item = self._client.get_item(TableName=self._table, Key=self._key(key)).get("Item")
        # The table can take days to delete an expired item.
        if item is None or int(item["expires_at"]["N"]) <= datetime.now(UTC).timestamp():
            return None
        return item["reply"]["S"]

    def put(self, key: str, text: str) -> None:
        expires = int((datetime.now(UTC) + self._keep).timestamp())
        item = self._key(key) | {"reply": {"S": text}, "expires_at": {"N": str(expires)}}
        self._client.put_item(TableName=self._table, Item=item)


def is_an_answer(text: str) -> bool:
    try:
        return Answer.model_validate_json(text, strict=True).answerable
    except ValidationError:
        return False


class CachedModel:
    """`worth_keeping` decides which replies are saved. A saved reply costs no tokens."""

    def __init__(
        self, model: ChatModel, name: str, replies: Replies, worth_keeping: Callable[[str], bool]
    ) -> None:
        self._model, self._name = model, name
        self._replies, self._worth_keeping = replies, worth_keeping

    def complete(
        self, *, system: str, prompt: str, schema: Mapping[str, Any], max_output_tokens: int
    ) -> ModelReply:
        everything = json.dumps([self._name, system, prompt, schema, max_output_tokens])
        key = sha256(everything.encode()).hexdigest()
        # Without the cache the app is slower, but still works.
        try:
            saved = self._replies.get(key)
        except Exception as error:
            logs.event(log, "cache failed", logging.WARNING, error=type(error).__name__)
            saved = None
        if saved is not None:
            return ModelReply(saved, 0, 0)
        reply = self._model.complete(
            system=system, prompt=prompt, schema=schema, max_output_tokens=max_output_tokens
        )
        if self._worth_keeping(reply.text):
            try:
                self._replies.put(key, reply.text)
            except Exception as error:
                logs.event(log, "cache failed", logging.WARNING, error=type(error).__name__)
        return reply
