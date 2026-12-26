"""Counts what one question costs."""

from collections.abc import Mapping
from decimal import Decimal
from typing import Any

from rag.models.interface import ChatModel, ModelReply
from rag.models.spending import Price


class Meter:
    """A chat model that adds up the tokens of its replies."""

    def __init__(self, model: ChatModel, price: Price) -> None:
        self._model, self._price = model, price
        self.replies: list[ModelReply] = []

    def complete(
        self, *, system: str, prompt: str, schema: Mapping[str, Any], max_output_tokens: int
    ) -> ModelReply:
        reply = self._model.complete(
            system=system, prompt=prompt, schema=schema, max_output_tokens=max_output_tokens
        )
        self.replies.append(reply)
        return reply

    @property
    def cost(self) -> Decimal:
        return sum(
            (self._price.cost(r.input_tokens, r.output_tokens) for r in self.replies), Decimal(0)
        )
