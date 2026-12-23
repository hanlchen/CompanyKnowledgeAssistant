"""Picks the documents to load. The same seed always gives the same selection."""

import random
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field

from rag.data.access import Label


@dataclass
class Selection:
    answers: list[str] = field(default_factory=list)
    personal: list[str] = field(default_factory=list)
    random: list[str] = field(default_factory=list)
    lookalikes: list[str] = field(default_factory=list)
    leak_tests: list[str] = field(default_factory=list)
    hidden_answers: list[str] = field(default_factory=list)
    not_loaded: list[str] = field(default_factory=list)

    @property
    def loaded(self) -> list[str]:
        return sorted(
            self.answers
            + self.hidden_answers
            + self.personal
            + self.random
            + self.lookalikes
            + self.leak_tests
        )


def quotas(sizes: Mapping[str, int], total: int, minimum: int) -> dict[str, int]:
    """Share `total` by size, with at least `minimum` each (or all of a smaller source)."""
    fixed: dict[str, int] = {}
    while True:
        rest = {name: size for name, size in sizes.items() if name not in fixed}
        left, weight = total - sum(fixed.values()), sum(rest.values())
        shares = {name: left * size / weight for name, size in rest.items()}
        low = {name: min(minimum, sizes[name]) for name in rest if shares[name] < minimum}
        if not low:
            break
        fixed |= low
    result = fixed | {name: int(share) for name, share in shares.items()}
    by_remainder = sorted(shares, key=lambda name: (int(shares[name]) - shares[name], name))
    for name in by_remainder[: total - sum(result.values())]:
        result[name] += 1
    return result


class Picker:
    def __init__(
        self,
        paths: Mapping[str, str],
        label: Callable[[str], Label],
        seed: int,
        hidden_share_kept: float,
    ) -> None:
        self._paths = paths
        self._label = label
        self._seed = seed
        self._keep = hidden_share_kept
        self._used: set[str] = set()
        self.selection = Selection()

    def _shuffled(self, ids: Iterable[str], name: str) -> list[str]:
        ordered = sorted(ids)
        random.Random(f"{self._seed}:{name}").shuffle(ordered)  # noqa: S311
        return ordered

    def answers(self, ids: Iterable[str]) -> None:
        for doc_id in sorted(set(ids)):
            visible = self._label(doc_id).visible
            (self.selection.answers if visible else self.selection.hidden_answers).append(doc_id)
            self._used.add(doc_id)

    def personal(self, ids: Iterable[str]) -> None:
        for doc_id in sorted(set(ids) - self._used):
            if self._label(doc_id).visible:
                self.selection.personal.append(doc_id)
                self._used.add(doc_id)

    def _swap_hidden(self, picks: list[str], name: str) -> tuple[list[str], int]:
        """Keep a small share of the hidden picks as leak tests. Returns visible and open slots."""
        visible = [d for d in picks if self._label(d).visible]
        hidden = self._shuffled((d for d in picks if not self._label(d).visible), f"leak:{name}")
        kept = round(len(hidden) * self._keep)
        self.selection.leak_tests += hidden[:kept]
        self.selection.not_loaded += hidden[kept:]
        self._used.update(picks)
        return visible, len(hidden) - kept

    def random_documents(self, total: int, minimum: int) -> None:
        by_source: dict[str, list[str]] = defaultdict(list)
        for doc_id, path in self._paths.items():
            by_source[path.split("/")[0]].append(doc_id)
        wanted = quotas({s: len(ids) for s, ids in by_source.items()}, total, minimum)
        for doc_id in self.selection.personal:
            wanted[self._paths[doc_id].split("/")[0]] -= 1

        waiting: dict[str, list[str]] = {}
        open_slots = 0
        for source in sorted(by_source):
            queue = [d for d in self._shuffled(by_source[source], source) if d not in self._used]
            picks, rest = queue[: wanted[source]], queue[wanted[source] :]
            visible, missing = self._swap_hidden(picks, source)
            replacements, waiting[source] = self._take_visible(rest, missing)
            self.selection.random += visible + replacements
            open_slots += missing - len(replacements)

        # A source can run out of visible documents. Its open slots go to the others by size.
        while open_slots:
            sizes = {s: len(by_source[s]) for s, rest in waiting.items() if rest}
            if not sizes:
                raise ValueError("Not enough visible documents")
            for source, count in quotas(sizes, open_slots, 0).items():
                extra, waiting[source] = self._take_visible(waiting[source], count)
                self.selection.random += extra
                open_slots -= len(extra)

    def _take_visible(self, queue: list[str], count: int) -> tuple[list[str], list[str]]:
        taken: list[str] = []
        for position, doc_id in enumerate(queue):
            if len(taken) == count:
                return taken, queue[position:]
            if self._label(doc_id).visible:
                taken.append(doc_id)
                self._used.add(doc_id)
        return taken, []

    def lookalike_documents(self, total: int) -> None:
        """Take turns between answer documents, picking from the folder of each."""

        def folder(doc_id: str) -> str:
            return self._paths[doc_id].rpartition("/")[0]

        wanted = {folder(d) for d in self.selection.answers}
        by_folder: dict[str, list[str]] = defaultdict(list)
        for doc_id in self._paths:
            if doc_id not in self._used and folder(doc_id) in wanted:
                by_folder[folder(doc_id)].append(doc_id)
        queues = {name: self._shuffled(ids, name)[::-1] for name, ids in sorted(by_folder.items())}
        turns = [folder(d) for d in self._shuffled(self.selection.answers, "turns")]

        def take(count: int, visible_only: bool) -> list[str]:
            taken: list[str] = []
            while len(taken) < count and any(queues.values()):
                for name in turns:
                    queue = queues.get(name, [])
                    while visible_only and queue and not self._label(queue[-1]).visible:
                        queue.pop()
                    if queue and len(taken) < count:
                        taken.append(queue.pop())
            return taken

        visible, missing = self._swap_hidden(take(total, visible_only=False), "lookalikes")
        replacements = take(missing, visible_only=True)
        self._used.update(replacements)
        self.selection.lookalikes += visible + replacements
