"""Runs the whole data step: select, label, normalize, split and report."""

import json
from collections import Counter
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

import yaml

from rag.data.access import EVALUATION, AccessRules, Label
from rag.data.normalize import Document, normalize
from rag.data.questions import Question, split
from rag.data.report import write_report
from rag.data.select import Picker


class Benchmark:
    """Reads single files by ID. Never lists or searches the folder of 512K files."""

    def __init__(self, root: Path, rules: AccessRules) -> None:
        self._root = root / "generated_data" / "sources"
        self._rules = rules
        self._labels: dict[str, Label] = {}
        self.paths: dict[str, str] = json.loads(
            (root / "generated_data" / "uuid_index.json").read_text()
        )

    def read(self, doc_id: str) -> Mapping[str, Any]:
        return json.loads((self._root / self.paths[doc_id]).read_text())

    def label(self, doc_id: str) -> Label:
        if doc_id not in self._labels:
            self._labels[doc_id] = self._rules.label(self.paths[doc_id], lambda: self.read(doc_id))
        return self._labels[doc_id]


def _write_lines(path: Path, lines: Iterable[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"{line}\n" for line in lines))


def _write_questions(path: Path, questions: list[Question]) -> None:
    _write_lines(path, (json.dumps(q, ensure_ascii=False) for q in questions))


def build(config: Path, output: Path, report: Path) -> str:
    """Write the data files and the report. Returns a short summary without any question."""
    settings = yaml.safe_load((config / "data.yaml").read_text())
    root = Path(settings["benchmark"]).expanduser()
    benchmark = Benchmark(root, AccessRules.load(config))
    if len(benchmark.paths) != settings["benchmark_documents"]:
        raise ValueError(f"The benchmark index has {len(benchmark.paths)} documents")
    questions = [
        json.loads(line) for line in (root / "questions.jsonl").read_text().splitlines() if line
    ]

    picker = Picker(
        benchmark.paths, benchmark.label, settings["seed"], settings["hidden_share_kept"]
    )
    picker.answers(d for q in questions for d in q["expected_doc_ids"])
    picker.personal(d for d, p in benchmark.paths.items() if p.startswith("google_drive/users/"))
    picker.random_documents(settings["random_documents"], settings["minimum_per_source"])
    picker.lookalike_documents(settings["lookalike_documents"])
    selection = picker.selection
    if len(set(selection.loaded)) != len(selection.loaded):
        raise ValueError("A document was selected twice")

    hidden_answers = set(selection.hidden_answers)

    def label(doc_id: str) -> Label:
        found = benchmark.label(doc_id)
        if doc_id in hidden_answers:
            return Label((*found.groups, EVALUATION), found.rule)
        return found

    documents: list[Document] = [
        normalize(d, benchmark.paths[d], benchmark.read(d), label(d)) for d in selection.loaded
    ]
    _write_lines(output / "documents.jsonl", (d.to_json() for d in documents))
    hidden = sorted(selection.hidden_answers + selection.not_loaded + selection.leak_tests)
    loaded = set(selection.loaded)
    _write_lines(
        output / "hidden.csv",
        ["doc_id,source,rule,loaded"]
        + [
            f"{d},{benchmark.paths[d].split('/')[0]},{benchmark.label(d).rule},{d in loaded}"
            for d in hidden
        ],
    )

    starter, development, test = split(
        questions,
        starter=settings["starter_questions"],
        development_share=settings["development_share"],
        seed=settings["seed"],
    )
    _write_questions(output / "eval" / "starter_20.jsonl", starter)
    _write_questions(output / "eval" / "dev_100.jsonl", development)
    _write_questions(output / "eval" / "test_400.jsonl", test)
    write_report(
        report,
        documents=documents,
        selection=selection,
        hidden_rules=Counter(
            (benchmark.paths[d].split("/")[0], benchmark.label(d).rule) for d in hidden
        ),
        development=development,
        test=test,
        seed=settings["seed"],
    )
    return (
        f"{len(documents)} documents, {len(selection.leak_tests)} of them hidden leak tests and "
        f"{len(hidden_answers)} hidden answers. "
        f"{len(starter)} starter, {len(development)} development and {len(test)} test questions."
    )
