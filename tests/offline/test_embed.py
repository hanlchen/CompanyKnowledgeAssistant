from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path

import numpy as np
import pytest
from fakes import HashEmbedder
from made_up import made_up

from rag.evals.sample import choose
from rag.index.embed import VectorStore, embed_all, estimate
from rag.models.interface import ModelUnavailableError
from rag.models.spending import Price, SpendingError

TEXTS = [f"text number {n}" for n in range(30)]


class Counting(HashEmbedder):
    def __init__(self, *, fail_first: int = 0, stop_after: int = 10**6) -> None:
        super().__init__()
        self.calls = 0
        self._fail_first = fail_first
        self._stop_after = stop_after

    def embed(self, text: str) -> list[float]:
        self.calls += 1
        if self.calls <= self._fail_first:
            raise ModelUnavailableError("ThrottlingException")
        if self.calls > self._stop_after:
            raise SpendingError("limit")
        return super().embed(text)


def fill(store: VectorStore, embedder: Counting) -> bool:
    return embed_all(TEXTS, store, embedder, lambda _: None, wait=lambda _: None)


def test_nothing_is_embedded_twice(tmp_path: Path) -> None:
    store, embedder = VectorStore(tmp_path / "v.sqlite"), Counting()
    assert fill(store, embedder)
    assert fill(store, embedder)
    assert embedder.calls == len(TEXTS)
    expected = np.array(HashEmbedder().embed(TEXTS[3]), dtype=np.float32)
    assert np.array_equal(store.get(TEXTS[3]), expected)


def test_a_stopped_run_continues_where_it_was(tmp_path: Path) -> None:
    store = VectorStore(tmp_path / "v.sqlite")
    with pytest.raises(SpendingError):
        fill(store, Counting(stop_after=10))
    assert len(store.missing(TEXTS)) == 20
    again = Counting()
    assert fill(VectorStore(tmp_path / "v.sqlite"), again)
    assert again.calls == 20


def test_busy_answers_are_tried_again(tmp_path: Path) -> None:
    embedder = Counting(fail_first=3)
    assert fill(VectorStore(tmp_path / "v.sqlite"), embedder)
    assert embedder.calls == len(TEXTS) + 3


def test_estimate() -> None:
    price = Price(Decimal("0.02"), Decimal(0))
    assert estimate(["x" * 4_000_000], price) == Decimal("0.03")
    assert estimate([], price) == 0


def test_the_sample_has_the_answers_and_some_hidden_documents(tmp_path: Path) -> None:
    documents = made_up(2000, hidden_every=10)
    questions = tmp_path / "q.jsonl"
    questions.write_text('{"expected_doc_ids": ["d1", "d2"]}\n{"expected_doc_ids": []}\n')
    chosen = choose(documents, questions, seed=1)
    ids = {d.doc_id for d in chosen}
    assert len(chosen) == 100
    assert {"d1", "d2"} <= ids
    assert sum(d.allowed_groups == ("hidden",) for d in chosen) >= 20
    assert choose(documents, questions, seed=1) == chosen


def test_many_readers_at_once(tmp_path: Path) -> None:
    store = VectorStore(tmp_path / "v.sqlite")
    fill(store, Counting())
    with ThreadPoolExecutor(8) as pool:
        vectors = list(pool.map(store.get, TEXTS * 50))
    assert all(np.array_equal(a, store.get(t)) for a, t in zip(vectors, TEXTS * 50, strict=True))
