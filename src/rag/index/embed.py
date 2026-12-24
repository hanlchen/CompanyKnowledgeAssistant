"""Embeds texts once and keeps the vectors on disk, so that nothing is paid for twice."""

import hashlib
import sqlite3
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from threading import Lock
from time import monotonic, sleep

import numpy as np

from rag.data.chunk import tokens
from rag.models.interface import Embedder, ModelUnavailableError
from rag.models.spending import Price, round_up

MARGIN = Decimal("1.5")
"""Titan may count more tokens than our estimate. The run stops if this isn't enough."""
TOKENS_PER_MINUTE = 240_000
"""The account allows 300,000."""
WORKERS = 8
ATTEMPTS = 5


class VectorStore:
    """Vectors by the hash of their text. The same text in two chunk setups is embedded once."""

    def __init__(self, file: Path) -> None:
        file.parent.mkdir(parents=True, exist_ok=True)
        self._lock = Lock()
        self._db = sqlite3.connect(file, check_same_thread=False)
        self._db.execute("CREATE TABLE IF NOT EXISTS vectors (hash TEXT PRIMARY KEY, vector BLOB)")

    @staticmethod
    def _hash(text: str) -> str:
        return hashlib.sha256(text.encode()).hexdigest()

    def missing(self, texts: Iterable[str]) -> list[str]:
        with self._lock:
            have = {row[0] for row in self._db.execute("SELECT hash FROM vectors")}
        return [text for text in dict.fromkeys(texts) if self._hash(text) not in have]

    def save(self, text: str, vector: Sequence[float]) -> None:
        data = np.array(vector, dtype=np.float32).tobytes()
        with self._lock, self._db:
            self._db.execute(
                "INSERT OR IGNORE INTO vectors VALUES (?, ?)", (self._hash(text), data)
            )

    def get(self, text: str) -> np.ndarray:
        query = "SELECT vector FROM vectors WHERE hash = ?"
        with self._lock:
            row = self._db.execute(query, (self._hash(text),)).fetchone()
        if row is None:
            raise KeyError("This text isn't embedded yet")
        return np.frombuffer(row[0], dtype=np.float32)


def estimate(texts: Sequence[str], price: Price) -> Decimal:
    """The most the run may spend."""
    return round_up(price.cost(sum(map(tokens, texts)), 0) * MARGIN)


def embed_all(
    texts: Sequence[str],
    store: VectorStore,
    embedder: Embedder,
    say: Callable[[str], None],
    *,
    tokens_per_minute: int = TOKENS_PER_MINUTE,
    wait: Callable[[float], None] = sleep,
) -> bool:
    """Embed and save what is missing. Run it again to continue after a stop."""
    todo = store.missing(texts)
    say(f"{len(todo)} texts to embed, {len(set(texts)) - len(todo)} already done.")
    lock, begin = Lock(), monotonic()
    planned = finished = 0

    def one(text: str) -> None:
        nonlocal planned, finished
        with lock:
            due = begin + planned * 60 / tokens_per_minute
            planned += tokens(text)
        if (early := due - monotonic()) > 0:
            wait(early)
        for attempt in range(1, ATTEMPTS + 1):
            try:
                store.save(text, embedder.embed(text))
                break
            except ModelUnavailableError:
                if attempt == ATTEMPTS:
                    raise
                wait(2.0**attempt)
        with lock:
            finished += 1
            if finished % 1000 == 0:
                say(f"{finished} of {len(todo)} done.")

    with ThreadPoolExecutor(WORKERS) as pool:
        futures = [pool.submit(one, text) for text in todo]
        try:
            for future in futures:
                future.result()
        except BaseException:
            pool.shutdown(cancel_futures=True)
            raise
    return not store.missing(texts)
