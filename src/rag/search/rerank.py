"""Puts the best chunks first with a small model on the CPU, and picks the ones to keep."""

import hashlib
import json
import math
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

LONGEST = 2048
"""The most tokens the model reads, question included. Our chunks are shorter than this."""
BATCH = 10


class Reranker(Protocol):
    def scores(self, question: str, texts: Sequence[str]) -> list[float]:
        """One score for each text. Higher is better."""
        ...


def download(settings: Mapping[str, Any], folder: Path) -> None:
    """Get the model files once. Each must match its checksum."""
    for name, checksum in settings["files"].items():
        file = folder / name
        if file.exists() and hashlib.sha256(file.read_bytes()).hexdigest() == checksum:
            continue
        url = f"https://huggingface.co/{settings['model']}/resolve/{settings['revision']}/{name}"
        with urlopen(url, timeout=60) as response:  # noqa: S310
            data = response.read()
        if hashlib.sha256(data).hexdigest() != checksum:
            raise ValueError(f"{name} doesn't match its checksum")
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)


def _tensors(file: Path) -> dict[str, np.ndarray]:
    """Read a safetensors file: the length of the header, the header, then the numbers."""
    data = file.read_bytes()
    start = 8 + int.from_bytes(data[:8], "little")
    header = json.loads(data[8:start])
    header.pop("__metadata__", None)
    return {
        name: np.frombuffer(
            data[start + part["data_offsets"][0] : start + part["data_offsets"][1]], np.float32
        ).reshape(part["shape"])
        for name, part in header.items()
    }


_erf = np.vectorize(math.erf, otypes=[np.float64])


class CrossEncoder:
    """The ettin reranker. Its ONNX file has no scoring layers, so they are applied here."""

    def __init__(self, folder: Path) -> None:
        self._tokenizer = Tokenizer.from_file(folder / "tokenizer.json").compile()
        self._padding = Padding(pad_id=self._tokenizer.token_to_id("[PAD]"))
        self._session = onnxruntime.InferenceSession(
            folder / "onnx/model_qint8_arm64.onnx", providers=["CPUExecutionProvider"]
        )
        self._dense = _tensors(folder / "2_Dense/model.safetensors")["linear.weight"]
        self._norm = _tensors(folder / "3_LayerNorm/model.safetensors")
        self._last = _tensors(folder / "4_Dense/model.safetensors")

    def scores(self, question: str, texts: Sequence[str]) -> list[float]:
        # Texts of similar length go together, so little time is lost on padding.
        order = sorted(range(len(texts)), key=lambda place: len(texts[place]))
        result = [0.0] * len(texts)
        for start in range(0, len(order), BATCH):
            places = order[start : start + BATCH]
            pairs = self._tokenizer.encode_batch(
                [(question, texts[place]) for place in places],
                padding=self._padding,
                truncation=Truncation(LONGEST, strategy="only_second"),
            )
            inputs = {
                "input_ids": np.array([pair.ids for pair in pairs], dtype=np.int64),
                "attention_mask": np.array([pair.attention_mask for pair in pairs], dtype=np.int64),
            }
            first_tokens = self._session.run(None, inputs)[0][:, 0]
            for place, score in zip(places, self._score(first_tokens), strict=True):
                result[place] = float(score)
        return result

    def _score(self, x: np.ndarray) -> np.ndarray:
        x = x @ self._dense.T
        x = x * 0.5 * (1 + _erf(x / math.sqrt(2)))
        x = (x - x.mean(1, keepdims=True)) / np.sqrt(x.var(1, keepdims=True) + 1e-5)
        x = x * self._norm["norm.weight"] + self._norm["norm.bias"]
        return (x @ self._last["linear.weight"].T + self._last["linear.bias"])[:, 0]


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
