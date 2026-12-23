"""Search on the laptop, to choose the chunk size before paying to embed and load everything."""

import json
import subprocess
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import asdict
from pathlib import Path
from typing import Any

import bm25s
import numpy as np
import Stemmer

from rag.data.chunk import Overlap, problems, split, tokens
from rag.data.normalize import Document
from rag.evals.search_metrics import average, first_place, recall, to_documents
from rag.index.embed import VectorStore
from rag.search.access import Scope
from rag.search.interface import Chunk

RESULTS = 50
RRF_K = 60


def commit() -> str:
    """The code version, marked if there are changes that aren't committed."""
    command = ["git", "describe", "--always", "--dirty", "--exclude=*"]
    return subprocess.run(command, capture_output=True, text=True, check=True).stdout.strip()  # noqa: S603


def load_documents(file: Path) -> list[Document]:
    with file.open() as lines:
        return [Document.from_json(line) for line in lines]


def checked_chunks(documents: Sequence[Document], size: int, overlap: Overlap) -> list[Chunk]:
    result = []
    for document in documents:
        chunks = split(document, size, overlap)
        if found := problems(document, chunks, size):
            raise ValueError(f"{document.doc_id}: {found}")
        result += [chunk for chunk, _ in chunks]
    return result


def by_words(texts: Sequence[str], allowed: np.ndarray, asked: Sequence[str]) -> list[list[int]]:
    """BM25 with English word forms, like the S3 Vectors index."""
    stemmer = Stemmer.Stemmer("english")
    index = bm25s.BM25(k1=1.2, b=0.75)
    settings: dict[str, Any] = {"stopwords": "en", "stemmer": stemmer, "show_progress": False}
    index.index(bm25s.tokenize(texts, **settings), show_progress=False)
    places, scores = index.retrieve(
        bm25s.tokenize(asked, **settings),
        k=min(RESULTS, len(texts)),
        weight_mask=allowed.astype(np.float32),
        show_progress=False,
    )
    return [
        [int(p) for p, score in zip(row, values, strict=True) if score > 0 and allowed[p]]
        for row, values in zip(places, scores, strict=True)
    ]


def by_meaning(
    texts: Sequence[str], allowed: np.ndarray, asked: Sequence[str], store: VectorStore
) -> list[list[int]]:
    """Exact vector search. Titan's vectors have length 1, so the product is the cosine."""
    matrix = np.stack([store.get(text) for text in texts])
    result = []
    for question in asked:
        scores = np.where(allowed, matrix @ store.get(question), -np.inf)
        best = np.argsort(-scores)[:RESULTS]
        result.append([int(p) for p in best if allowed[p]])
    return result


def merged(first: Sequence[int], second: Sequence[int]) -> list[int]:
    scores: dict[int, float] = defaultdict(float)
    for ranking in (first, second):
        for rank, place in enumerate(ranking, start=1):
            scores[place] += 1 / (RRF_K + rank)
    return sorted(scores, key=lambda place: (-scores[place], place))[:RESULTS]


def run(
    documents: Sequence[Document],
    questions: Path,
    scope: Scope,
    size: int,
    overlap: Overlap,
    store: VectorStore | None = None,
) -> Mapping[str, Any]:
    """Without a store, only the free keyword search runs."""
    chunks = checked_chunks(documents, size, overlap)
    texts = [chunk.text for chunk in chunks]
    allowed = np.array([scope.allows(chunk) for chunk in chunks])
    questions_ = [json.loads(line) for line in questions.read_text().splitlines()]
    asked = [question["question"] for question in questions_]

    rankings = {"keyword": by_words(texts, allowed, asked)}
    if store is not None:
        rankings["vector"] = by_meaning(texts, allowed, asked, store)
        both = zip(rankings["keyword"], rankings["vector"], strict=True)
        rankings["hybrid"] = [merged(a, b) for a, b in both]

    scores = {}
    for name, ranking in rankings.items():
        by_type: dict[str, list[tuple[list[str], list[str]]]] = defaultdict(list)
        each, places = {}, {}
        for question, row in zip(questions_, ranking, strict=True):
            pair = (to_documents(chunks[p].key for p in row), question["expected_doc_ids"])
            by_type[question["question_type"]].append(pair)
            if question["expected_doc_ids"]:
                each[question["question_id"]] = recall(*pair)
                places[question["question_id"]] = first_place(*pair)
        scores[name] = {
            "all": asdict(average([pair for pairs in by_type.values() for pair in pairs])),
            "by_type": {kind: asdict(average(by_type[kind])) for kind in sorted(by_type)},
            "recall_by_question": each,
            "first_place_by_question": places,
        }
    return {
        "setup": {"where": "laptop", "chunk_tokens": size, "overlap": overlap},
        "commit": commit(),
        "documents": len(documents),
        "chunks": len(chunks),
        "estimated_tokens": sum(map(tokens, texts)),
        "scores": scores,
    }
