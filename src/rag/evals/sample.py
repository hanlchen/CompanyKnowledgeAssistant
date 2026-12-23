"""A small sample to try before paying to embed everything."""

import json
import random
from collections.abc import Sequence
from pathlib import Path

from rag.data.access import EVALUATION, HIDDEN
from rag.data.normalize import Document

SHARE = 0.05
LEAK_TESTS = 20


def choose(documents: Sequence[Document], questions: Path, seed: int) -> list[Document]:
    """The answers to the development questions, some hidden documents, and random others."""
    lines = questions.read_text().splitlines()
    answers = {doc_id for line in lines for doc_id in json.loads(line)["expected_doc_ids"]}
    pick = random.Random(seed)  # noqa: S311
    leaks = [
        d.doc_id
        for d in documents
        if HIDDEN in d.allowed_groups and EVALUATION not in d.allowed_groups
    ]
    chosen = answers | set(pick.sample(sorted(leaks), min(LEAK_TESTS, len(leaks))))
    others = sorted({d.doc_id for d in documents} - chosen)
    wanted = max(round(len(documents) * SHARE) - len(chosen), 0)
    chosen |= set(pick.sample(others, wanted))
    return [d for d in documents if d.doc_id in chosen]
