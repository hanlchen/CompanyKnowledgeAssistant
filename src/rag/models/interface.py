"""What the rest of the code needs from the models."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol


class ModelUnavailableError(Exception):
    """The model timed out, was throttled or is down."""


@dataclass(frozen=True)
class ModelReply:
    """Raw reply text. The caller must check it: it may not match the requested schema."""

    text: str
    input_tokens: int
    output_tokens: int


class ChatModel(Protocol):
    def complete(
        self, *, system: str, prompt: str, schema: Mapping[str, Any], max_output_tokens: int
    ) -> ModelReply:
        """Ask for JSON matching `schema`. Raises ModelUnavailableError."""
        ...


class Embedder(Protocol):
    def embed(self, text: str) -> list[float]: ...
