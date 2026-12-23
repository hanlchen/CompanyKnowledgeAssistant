"""Writes docs/DATA_REPORT.md. It holds totals only, never a question."""

import random
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path

from rag.data.normalize import Document
from rag.data.questions import Question
from rag.data.select import Selection


def _table(header: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(str(cell) for cell in line) + " |" for line in lines)


def _group_name(document: Document) -> str:
    return (
        "own files"
        if document.allowed_groups[0].startswith("user:")
        else "+".join(document.allowed_groups)
    )


def _review(documents: Sequence[Document], seed: int) -> str:
    rng = random.Random(f"{seed}:review")  # noqa: S311

    def some(count: int, *groups: str, source: str | None = None) -> list[Document]:
        pool = [
            d
            for d in documents
            if (not groups or set(groups) & set(d.allowed_groups))
            and (source is None or d.source == source)
        ]
        return rng.sample(pool, min(count, len(pool)))

    sources = sorted({d.source for d in documents})
    mixed = [some(1, source=s)[0] for s in sources] + some(1)
    parts = [
        ("Any 10, all sources", mixed),
        ("Engineer can see", some(10, "engineering", "company")),
        ("Sales can see", some(10, "sales", "company")),
        ("Nobody can see", some(5, "hidden")),
    ]
    for person in ("ethan_park", "rohan_mehta"):
        group = f"user:{person}"
        parts.append((f"{person}: email", some(3, group, source="gmail")))
        parts.append((f"{person}: Drive", some(3, group, source="google_drive")))
    rows = [(name, d.source, f"`{d.doc_id}`") for name, docs in parts for d in docs]
    return _table(["Check", "Source", "Document"], rows)


def write_report(
    path: Path,
    *,
    documents: Sequence[Document],
    selection: Selection,
    hidden_rules: Mapping[tuple[str, str], int],
    development: Sequence[Question],
    test: Sequence[Question],
    seed: int,
) -> None:
    counts = Counter((d.source, _group_name(d)) for d in documents)
    sources = sorted({d.source for d in documents})
    groups = ["company", "engineering", "sales", "own files", "hidden"]
    by_source = [
        [s, *(counts[s, g] for g in groups), sum(counts[s, g] for g in groups)] for s in sources
    ]
    by_source.append(
        ["**Total**", *(sum(counts[s, g] for s in sources) for g in groups), len(documents)]
    )
    picked = [
        ("Answer documents, visible", len(selection.answers)),
        ("Answer documents, hidden and not loaded", len(selection.hidden_answers)),
        ("Personal Drive files of the test users", len(selection.personal)),
        ("Random", len(selection.random)),
        ("Lookalikes", len(selection.lookalikes)),
        ("Hidden documents loaded as leak tests", len(selection.leak_tests)),
        ("Hidden documents picked but not loaded", len(selection.not_loaded)),
    ]
    types = sorted({q["question_type"] for q in development})

    def scorable(questions: Sequence[Question], name: str | None = None) -> str:
        chosen = [q for q in questions if name in (None, q["question_type"])]
        return f"{sum(q['scorable'] for q in chosen)} of {len(chosen)}"

    question_rows = [(t, scorable(development, t), scorable(test, t)) for t in types]
    question_rows.append(("**Total**", scorable(development), scorable(test)))
    empty = [d.doc_id for d in documents if not d.body]
    undated = Counter(d.source for d in documents if d.updated_at is None)
    text = f"""# Data report

Written by `uv run rag data build`. Don't edit it by hand.

## Loaded documents, by who may see them
{_table(["Source", *groups, "Total"], by_source)}

## How they were picked
{_table(["Group", "Documents"], picked)}

## Hidden documents that were picked, by rule
{_table(["Source", "Rule", "Documents"], [(s, r, n) for (s, r), n in sorted(hidden_rules.items())])}

## Questions that can be scored
A question can't be scored if one of its answer documents is hidden.

{_table(["Type", "Development", "Test"], question_rows)}

## Problems
- Documents without text: {len(empty)}{" (" + ", ".join(empty) + ")" if empty else ""}
- Documents without a readable last-changed date: {dict(sorted(undated.items())) or 0}

## Documents for Han to check
Show one with `uv run rag data show <document>`.

{_review(documents, seed)}
"""
    path.write_text(text)
