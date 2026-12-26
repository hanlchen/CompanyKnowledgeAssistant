"""Loads chunks and their vectors into the search index, and checks what is really there."""

import json
import sqlite3
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from typing import Any

from rag.index.embed import VectorStore
from rag.models.spending import Allowance, round_up
from rag.search.interface import Chunk

BATCH = 500
"""The most vectors AWS takes in one call."""
PARTS = 8
VECTOR_BYTES = 4 * 1024
GIGABYTE = 10**9
MARGIN = Decimal("1.2")


def metadata(chunk: Chunk) -> dict[str, Any]:
    """What is stored next to the vector. Empty fields are left out."""
    fields = {name: value for name, value in asdict(chunk).items() if value is not None}
    del fields["key"]
    return fields | {"allowed_groups": list(chunk.allowed_groups)}


def written_bytes(chunk: Chunk) -> int:
    return VECTOR_BYTES + len(chunk.key) + len(json.dumps(metadata(chunk)).encode())


def cost(chunks: Sequence[Chunk], per_gigabyte: Decimal) -> Decimal:
    return per_gigabyte * sum(map(written_bytes, chunks)) / GIGABYTE


def estimate(chunks: Sequence[Chunk], per_gigabyte: Decimal) -> Decimal:
    return round_up(cost(chunks, per_gigabyte) * MARGIN)


class Manifest:
    """Which chunks are loaded, on disk. A chunk is loaded again only if it changed."""

    def __init__(self, file: Path, index: str) -> None:
        file.parent.mkdir(parents=True, exist_ok=True)
        self._index = index
        self._db = sqlite3.connect(file)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS loaded (name TEXT, key TEXT, hash TEXT, "
            "PRIMARY KEY (name, key))"
        )

    @staticmethod
    def _hash(chunk: Chunk) -> str:
        return sha256(json.dumps(metadata(chunk), sort_keys=True).encode()).hexdigest()

    def missing(self, chunks: Sequence[Chunk]) -> list[Chunk]:
        query = "SELECT key, hash FROM loaded WHERE name = ?"
        have = dict(self._db.execute(query, (self._index,)))
        return [chunk for chunk in chunks if have.get(chunk.key) != self._hash(chunk)]

    def forget(self, keys: Sequence[str]) -> None:
        rows = [(self._index, key) for key in keys]
        with self._db:
            self._db.executemany("DELETE FROM loaded WHERE name = ? AND key = ?", rows)

    def keys(self) -> set[str]:
        query = "SELECT key FROM loaded WHERE name = ?"
        return {row[0] for row in self._db.execute(query, (self._index,))}

    def add(self, chunks: Sequence[Chunk]) -> None:
        rows = [(self._index, chunk.key, self._hash(chunk)) for chunk in chunks]
        with self._db:
            self._db.executemany("INSERT OR REPLACE INTO loaded VALUES (?, ?, ?)", rows)


@dataclass(frozen=True)
class Stored:
    """What the index holds for one chunk."""

    groups: frozenset[str]
    text: str
    """Its fingerprint."""


def listed(client: Any, bucket: str, index: str) -> dict[str, Stored]:  # noqa: ANN401
    """Everything in the index, by key. AWS splits it into parts that are read side by side."""

    def part(number: int) -> dict[str, Stored]:
        found: dict[str, Stored] = {}
        more: dict[str, str] = {}
        while True:
            page = client.list_vectors(
                vectorBucketName=bucket,
                indexName=index,
                maxResults=1000,
                returnMetadata=True,
                segmentCount=PARTS,
                segmentIndex=number,
                **more,
            )
            for vector in page["vectors"]:
                fields = vector["metadata"]
                text = sha256(fields["text"].encode()).hexdigest()
                found[vector["key"]] = Stored(frozenset(fields["allowed_groups"]), text)
            if not page.get("nextToken"):
                return found
            more = {"nextToken": page["nextToken"]}

    with ThreadPoolExecutor(PARTS) as pool:
        return {
            key: stored for found in pool.map(part, range(PARTS)) for key, stored in found.items()
        }


def differences(
    client: Any,  # noqa: ANN401
    bucket: str,
    index: str,
    chunks: Sequence[Chunk],
) -> dict[str, int]:
    """Compare the index with the chunks that should be in it. All zeros means they agree."""
    wanted = {chunk.key: set(chunk.allowed_groups) for chunk in chunks}
    found = listed(client, bucket, index)
    return {
        "missing": len(wanted.keys() - found.keys()),
        "unexpected": len(found.keys() - wanted.keys()),
        "wrong access": sum(
            found[key].groups != wanted[key] for key in wanted.keys() & found.keys()
        ),
    }


def load(
    chunks: Sequence[Chunk],
    store: VectorStore,
    manifest: Manifest,
    client: Any,  # noqa: ANN401
    bucket: str,
    index: str,
    allowance: Allowance,
    per_gigabyte: Decimal,
    say: Callable[[str], None],
) -> bool:
    """Load what is missing, then check the whole index. Run it again to continue."""
    todo = manifest.missing(chunks)
    say(f"{len(todo)} chunks to load, {len(chunks) - len(todo)} already done.")
    for start in range(0, len(todo), BATCH):
        batch = todo[start : start + BATCH]
        vectors = [
            {
                "key": chunk.key,
                "data": {"float32": store.get(chunk.text).tolist()},
                "metadata": metadata(chunk),
            }
            for chunk in batch
        ]
        price = cost(batch, per_gigabyte)
        allowance.reserve(price)
        try:
            client.put_vectors(vectorBucketName=bucket, indexName=index, vectors=vectors)
        finally:
            allowance.settle(price, price)
        manifest.add(batch)
        if (start // BATCH + 1) % 20 == 0:
            say(f"{start + len(batch)} of {len(todo)} loaded.")
    result = differences(client, bucket, index, chunks)
    say(f"{len(chunks)} chunks should be in {index}. Differences: {result}.")
    return not any(result.values())
