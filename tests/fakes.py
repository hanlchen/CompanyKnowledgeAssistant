"""Offline stand-ins for S3 Vectors, Bedrock and Cognito.

They prove our code, not how AWS behaves. Contract tests do that from Stage 2.
"""

import hashlib
import json
import math
import re
import time
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import asdict
from decimal import Decimal
from typing import Any

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

from rag.api.answers import Saved
from rag.api.history import SavedTurn
from rag.api.limits import LimitError
from rag.api.login import SignedTokens, User
from rag.models.interface import ModelReply
from rag.search.interface import Chunk, Filter, SearchHit

RRF_K = 60


def _words(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def matches(where: Filter, fields: Mapping[str, Any]) -> bool:
    """Apply the parts of the S3 Vectors filter format we use. Anything else is an error."""
    if len(where) != 1:
        raise ValueError(f"Expected one condition, got {len(where)}")
    name, condition = next(iter(where.items()))
    if name == "$or":
        if not condition:
            raise ValueError("$or needs at least one condition")
        # Check every condition, so a bad one is never hidden by an earlier match.
        return any([matches(part, fields) for part in condition])
    if name == "$and":
        if not condition:
            raise ValueError("$and needs at least one condition")
        return all([matches(part, fields) for part in condition])
    if name.startswith("$") or not isinstance(condition, Mapping) or list(condition) != ["$eq"]:
        raise ValueError(f"Unsupported filter: {where}")
    value = fields.get(name)
    wanted = condition["$eq"]
    return wanted in value if isinstance(value, tuple) else value == wanted


class HashEmbedder:
    """Texts that share words get similar vectors. The same text always gets the same vector."""

    def __init__(self, dimensions: int = 256) -> None:
        self.dimensions = dimensions

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        for word in _words(text):
            digest = hashlib.sha256(word.encode()).digest()
            vector[int.from_bytes(digest[:4]) % self.dimensions] += 1.0
        length = math.hypot(*vector) or 1.0
        return [x / length for x in vector]


class MemoryIndex:
    """Keyword (BM25), vector and hybrid search over a few chunks in memory."""

    def __init__(self, chunks: Sequence[Chunk], embedder: HashEmbedder) -> None:
        self._chunks = {chunk.key: chunk for chunk in chunks}
        self._words = {key: Counter(_words(chunk.text)) for key, chunk in self._chunks.items()}
        self._vectors = {key: embedder.embed(chunk.text) for key, chunk in self._chunks.items()}

    def query(
        self,
        *,
        where: Filter,
        text: str | None = None,
        vector: Sequence[float] | None = None,
        limit: int = 50,
    ) -> list[SearchHit]:
        if text is None and vector is None:
            raise ValueError("Give text, a vector or both")
        allowed = [key for key, chunk in self._chunks.items() if matches(where, vars(chunk))]
        rankings = []
        if text is not None:
            rankings.append(self._by_text(text, allowed))
        if vector is not None:
            rankings.append(self._by_vector(vector, allowed))
        scores = rankings[0] if len(rankings) == 1 else self._merge(rankings)
        best = sorted(scores, key=lambda key: (-scores[key], key))[:limit]
        return [SearchHit(self._chunks[key], scores[key]) for key in best]

    def read(self, keys: Sequence[str]) -> list[Chunk]:
        return [self._chunks[key] for key in keys if key in self._chunks]

    def _by_text(self, text: str, keys: list[str]) -> dict[str, float]:
        k1, b = 1.2, 0.75
        average = sum(w.total() for w in self._words.values()) / max(len(self._words), 1)
        scores: dict[str, float] = {}
        for word in set(_words(text)):
            containing = sum(word in words for words in self._words.values())
            rarity = math.log(1 + (len(self._words) - containing + 0.5) / (containing + 0.5))
            for key in keys:
                count = self._words[key][word]
                if count:
                    size = k1 * (1 - b + b * self._words[key].total() / average)
                    gain = rarity * count * (k1 + 1) / (count + size)
                    scores[key] = scores.get(key, 0.0) + gain
        return scores

    def _by_vector(self, vector: Sequence[float], keys: list[str]) -> dict[str, float]:
        return {
            key: sum(a * b for a, b in zip(vector, self._vectors[key], strict=True)) for key in keys
        }

    @staticmethod
    def _merge(rankings: list[dict[str, float]]) -> dict[str, float]:
        merged: dict[str, float] = {}
        for scores in rankings:
            for rank, key in enumerate(sorted(scores, key=lambda k: (-scores[k], k)), start=1):
                merged[key] = merged.get(key, 0.0) + 1 / (RRF_K + rank)
        return merged


class ScriptedModel:
    """Gives the prepared replies in order. An exception in the list is raised instead."""

    def __init__(self, replies: Sequence[str | Exception]) -> None:
        self._replies = list(replies)
        self.prompts: list[str] = []

    def complete(
        self, *, system: str, prompt: str, schema: Mapping[str, Any], max_output_tokens: int
    ) -> ModelReply:
        self.prompts.append(prompt)
        if not self._replies:
            raise AssertionError("The model was called more often than the test expected")
        reply = self._replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return ModelReply(reply, len(_words(system + " " + prompt)), len(_words(reply)))


class LocalLogin:
    """Signs and checks tokens shaped like Cognito ID tokens."""

    issuer = "https://login.test/pool"
    audience = "test-client"

    def __init__(self) -> None:
        self._key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    def issue(self, username: str, groups: Sequence[str], **changes: Any) -> str:  # noqa: ANN401
        now = int(time.time())
        claims = {
            "sub": f"id-{username}",
            "cognito:username": username,
            "cognito:groups": list(groups),
            "token_use": "id",
            "iss": self.issuer,
            "aud": self.audience,
            "iat": now,
            "exp": now + 3600,
        }
        return jwt.encode(claims | changes, self._key, algorithm="RS256")

    def verify(self, token: str) -> User:
        """The real check, with our own key instead of Cognito's."""
        key = self._key.public_key()
        return SignedTokens(self.issuer, self.audience, lambda _: key).verify(token)


class EverythingModel:
    """The worst model for keeping secrets: it repeats all it was shown, and cites all of it."""

    def complete(
        self, *, system: str, prompt: str, schema: Mapping[str, Any], max_output_tokens: int
    ) -> ModelReply:
        shown = prompt.partition("The chunks end here.")[0]
        ids = re.findall(r'<chunk id="(c\d+)"', shown)
        claim = {"text": shown, "chunk_ids": ids, "conflict": False}
        return ModelReply(json.dumps({"answerable": True, "claims": [claim]}), 100, 10)


class MemoryLimits:
    def __init__(self, questions: int = 1000) -> None:
        self._left = questions
        self.spent: list[Decimal] = []

    def take(self, user_id: str) -> None:
        if self._left == 0:
            raise LimitError("Questions a day")
        self._left -= 1

    def settle(self, dollars: Decimal) -> None:
        self.spent.append(dollars)


class MemoryAnswers:
    def __init__(self) -> None:
        self.saved: dict[tuple[str, str], dict[str, Any]] = {}

    def save(self, user_id: str, trace_id: str, answer: Saved) -> None:
        self.saved[user_id, trace_id] = asdict(answer)

    def rate(self, user_id: str, trace_id: str, helpful: bool | None) -> bool:
        if (user_id, trace_id) not in self.saved:
            return False
        self.saved[user_id, trace_id]["helpful"] = helpful
        return True


class MemoryHistory:
    def __init__(self) -> None:
        self.saved: dict[tuple[str, str], list[SavedTurn]] = {}

    def add(self, user_id: str, conversation_id: str, turn: SavedTurn) -> None:
        self.saved.setdefault((user_id, conversation_id), []).append(turn)

    def read(self, user_id: str, conversation_id: str) -> list[SavedTurn]:
        return list(self.saved.get((user_id, conversation_id), []))
