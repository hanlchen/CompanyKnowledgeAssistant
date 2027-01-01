"""The spending guard. Nothing calls a paid model without an Allowance from here."""

import fcntl
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from decimal import ROUND_UP, Decimal
from pathlib import Path
from threading import Lock

import yaml

LIMIT = Decimal(40)
SMALLEST = Decimal("0.0001")
NOT_FINISHED = "not finished"
HEADER = "| Date | Stage |"


class SpendingError(Exception):
    """The run or call isn't approved, or would cost too much."""


def round_up(amount: Decimal) -> Decimal:
    return amount.quantize(SMALLEST, ROUND_UP)


@dataclass(frozen=True)
class Price:
    """US dollars per 1 million tokens."""

    input: Decimal
    output: Decimal

    def cost(self, input_tokens: int, output_tokens: int) -> Decimal:
        return (self.input * input_tokens + self.output * output_tokens) / 1_000_000


def load_prices(file: Path) -> dict[str, Price]:
    prices = yaml.safe_load(file.read_text())["models"]["prices"]
    return {
        m: Price(Decimal(str(p["input"])), Decimal(str(p["output"]))) for m, p in prices.items()
    }


class Allowance:
    """The most one run may spend. Every call reserves its highest possible cost first."""

    def __init__(self, limit: Decimal) -> None:
        self._limit = limit
        self._lock = Lock()
        self._reserved = Decimal(0)
        self.spent = Decimal(0)
        self.input_tokens = 0
        self.output_tokens = 0

    def reserve(self, amount: Decimal) -> None:
        with self._lock:
            if self.spent + self._reserved + amount > self._limit:
                raise SpendingError(f"This call could pass the run's limit of ${self._limit}")
            self._reserved += amount

    def settle(
        self, reserved: Decimal, actual: Decimal, input_tokens: int = 0, output_tokens: int = 0
    ) -> None:
        with self._lock:
            self._reserved -= reserved
            self.spent += actual
            self.input_tokens += input_tokens
            self.output_tokens += output_tokens


@dataclass(frozen=True)
class Row:
    date: str
    stage: str
    what: str
    tokens: str
    estimated: Decimal
    actual: Decimal | None

    @property
    def counted(self) -> Decimal:
        return self.estimated if self.actual is None else self.actual


class Ledger:
    """The cost table in docs/COSTS.md."""

    def __init__(self, file: Path) -> None:
        self._file = file

    def total(self) -> Decimal:
        return sum((row.counted for row in self._read(self._file.read_text())[1]), Decimal(0))

    def reserve(self, stage: str, what: str, estimate: Decimal) -> int:
        """Record a run before it starts, so that a crash can't hide its cost."""
        with self._change() as rows:
            total = sum((row.counted for row in rows), Decimal(0))
            if total + estimate > LIMIT:
                raise SpendingError(
                    f"${total} is spent and this could cost ${estimate}. The limit is ${LIMIT}"
                )
            today = datetime.now(UTC).strftime("%Y-%m-%d")
            rows.append(Row(today, stage, what, "", estimate, None))
            return len(rows) - 1

    def settle(self, index: int, tokens: str, actual: Decimal) -> None:
        with self._change() as rows:
            rows[index] = replace(rows[index], tokens=tokens, actual=actual)

    @contextmanager
    def _change(self) -> Iterator[list[Row]]:
        with self._file.open("r+") as file:
            fcntl.flock(file, fcntl.LOCK_EX)
            intro, rows = self._read(file.read())
            yield rows
            file.seek(0)
            file.write(intro + self._format(rows))
            file.truncate()

    @staticmethod
    def _read(text: str) -> tuple[str, list[Row]]:
        lines = text.splitlines(keepends=True)
        starts = [n for n, line in enumerate(lines) if line.startswith(HEADER)]
        if len(starts) != 1:
            raise SpendingError("Can't find the cost table")
        first = starts[0] + 2
        rows = []
        for line in lines[first:]:
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) != 7:
                raise SpendingError(f"Can't read this line of the cost table: {line.strip()}")
            date, stage, what, tokens, estimated, actual, _ = cells
            paid = None if actual == NOT_FINISHED else Decimal(actual.removeprefix("$"))
            rows.append(Row(date, stage, what, tokens, Decimal(estimated.removeprefix("$")), paid))
        return "".join(lines[:first]), rows

    @staticmethod
    def _format(rows: list[Row]) -> str:
        total, text = Decimal(0), ""
        for row in rows:
            total += row.counted
            actual = NOT_FINISHED if row.actual is None else f"${row.actual}"
            text += f"| {row.date} | {row.stage} | {row.what} | {row.tokens} "
            text += f"| ${row.estimated} | {actual} | ${total} |\n"
        return text


@contextmanager
def paid_run(
    ledger: Ledger, *, stage: str, what: str, estimate: Decimal, approved: Decimal | None
) -> Iterator[Allowance]:
    """Allow spending up to `estimate`, if Han approved at least that much."""
    if approved is None:
        raise SpendingError("Not approved. Add --approve-usd with the amount Han approved")
    if not approved.is_finite() or estimate > approved:
        raise SpendingError(f"This could cost ${estimate}, but ${approved} was approved")
    row = ledger.reserve(stage, what, estimate)
    allowance = Allowance(estimate)
    try:
        yield allowance
    finally:
        tokens = f"{allowance.input_tokens:,} / {allowance.output_tokens:,}"
        ledger.settle(row, tokens, round_up(allowance.spent))
