"""Puts the best chunks first with a small model on the CPU, and picks the ones to keep."""

import hashlib
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any, Protocol
from urllib.request import urlopen

import numpy as np
import onnxruntime
from tokenizers import Padding, Tokenizer, Truncation

from rag.search.interface import SearchHit

LONGEST = 512
"""The most tokens the model reads, question included. The end of a longer chunk is cut."""
BATCH = 10


class Reranker(Protocol):
    def scores(self, question: str, texts: Sequence[str]) -> list[float]:
        """One score for each text. Higher is better."""
        ...


def download(settings: Mapping[str, Any], folder: Path) -> None:
    """Get the model files once. Each must match its checksum."""
    folder.mkdir(parents=True, exist_ok=True)
    for name, checksum in settings["files"].items():
        file = folder / Path(name).name
        if file.exists() and hashlib.sha256(file.read_bytes()).hexdigest() == checksum:
            continue
        url = f"https://huggingface.co/{settings['model']}/resolve/{settings['revision']}/{name}"
        with urlopen(url, timeout=60) as response:  # noqa: S310
            data = response.read()
        if hashlib.sha256(data).hexdigest() != checksum:
            raise ValueError(f"{name} doesn't match its checksum")
        file.write_bytes(data)


class CrossEncoder:
    def __init__(self, folder: Path) -> None:
        self._tokenizer = Tokenizer.from_file(folder / "tokenizer.json").compile()
        model = next(folder.glob("*.onnx"))
        self._session = onnxruntime.InferenceSession(model, providers=["CPUExecutionProvider"])

    def scores(self, question: str, texts: Sequence[str]) -> list[float]:
        # Texts of similar length go together, so little time is lost on padding.
        order = sorted(range(len(texts)), key=lambda place: len(texts[place]))
        result = [0.0] * len(texts)
        for start in range(0, len(order), BATCH):
            places = order[start : start + BATCH]
            pairs = self._tokenizer.encode_batch(
                [(question, texts[place]) for place in places],
                padding=Padding(),
                truncation=Truncation(LONGEST, strategy="only_second"),
            )
            inputs = {
                "input_ids": np.array([pair.ids for pair in pairs], dtype=np.int64),
                "attention_mask": np.array([pair.attention_mask for pair in pairs], dtype=np.int64),
                "token_type_ids": np.array([pair.type_ids for pair in pairs], dtype=np.int64),
            }
            for place, row in zip(places, self._session.run(None, inputs)[0], strict=True):
                result[place] = float(row[0])
        return result


def rerank(reranker: Reranker, question: str, hits: Sequence[SearchHit]) -> list[SearchHit]:
    scores = reranker.scores(question, [hit.chunk.text for hit in hits])
    scored = [replace(hit, score=score) for hit, score in zip(hits, scores, strict=True)]
    return sorted(scored, key=lambda hit: -hit.score)


def keep(hits: Sequence[SearchHit], limit: int, per_document: int = 2) -> list[SearchHit]:
    """The first hits, with only a few from the same document."""
    result: list[SearchHit] = []
    used: Counter[str] = Counter()
    for hit in hits:
        if len(result) == limit:
            break
        if used[hit.chunk.doc_id] < per_document:
            used[hit.chunk.doc_id] += 1
            result.append(hit)
    return result
