from decimal import Decimal
from pathlib import Path

import pytest
from typer.testing import CliRunner

import rag.cli
from rag.models.spending import (
    Allowance,
    Ledger,
    Price,
    SpendingError,
    load_prices,
    paid_run,
)

ROOT = Path(__file__).parents[2]
EMPTY = """# Costs

| Date | Stage | What ran | Tokens in / out | Estimated | Actual | Total so far |
|---|---|---|---|---|---|---|
"""


@pytest.fixture
def file(tmp_path: Path) -> Path:
    file = tmp_path / "COSTS.md"
    file.write_text(EMPTY)
    return file


def spend(file: Path, estimate: str, approved: str | None, actual: str) -> None:
    with paid_run(
        Ledger(file),
        stage="2",
        what="test",
        estimate=Decimal(estimate),
        approved=None if approved is None else Decimal(approved),
    ) as allowance:
        allowance.reserve(Decimal(actual))
        allowance.settle(Decimal(actual), Decimal(actual), 1200, 30)


@pytest.mark.parametrize("approved", [None, "0.99", "0", "-5", "NaN", "Infinity"])
def test_refused_without_enough_approval(file: Path, approved: str | None) -> None:
    with pytest.raises(SpendingError):
        spend(file, "1", approved, "0.1")
    assert file.read_text() == EMPTY


def test_a_run_is_logged_and_added_up(file: Path) -> None:
    spend(file, "1", "1", "0.25")
    spend(file, "2", "5", "0.00001")
    assert Ledger(file).total() == Decimal("0.2501")
    last = file.read_text().splitlines()[-1]
    assert last.endswith("| 2 | test | 1,200 / 30 | $2 | $0.0001 | $0.2501 |")


def test_refused_past_the_total_limit(file: Path) -> None:
    spend(file, "39", "39", "39")
    before = file.read_text()
    with pytest.raises(SpendingError, match="limit"):
        spend(file, "1.01", "100", "0.1")
    assert file.read_text() == before
    spend(file, "1", "1", "1")
    assert Ledger(file).total() == 40


def test_a_failed_run_keeps_what_it_spent(file: Path) -> None:
    def fail() -> None:
        with paid_run(
            Ledger(file), stage="2", what="x", estimate=Decimal(1), approved=Decimal(1)
        ) as allowance:
            allowance.reserve(Decimal("0.5"))
            allowance.settle(Decimal("0.5"), Decimal("0.4"))
            raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        fail()
    assert Ledger(file).total() == Decimal("0.4")


def test_a_run_that_never_finished_counts_in_full(file: Path) -> None:
    Ledger(file).reserve("2", "crashed", Decimal(3))
    assert "not finished" in file.read_text()
    assert Ledger(file).total() == 3


def test_an_unreadable_table_stops_spending(file: Path) -> None:
    file.write_text(EMPTY + "| 2026-12-23 | 2 | edited by hand |\n")
    with pytest.raises(SpendingError):
        spend(file, "1", "1", "1")
    file.write_text("# Costs\n")
    with pytest.raises(SpendingError):
        spend(file, "1", "1", "1")


def test_a_call_cannot_pass_the_allowance() -> None:
    allowance = Allowance(Decimal(1))
    allowance.reserve(Decimal("0.6"))
    with pytest.raises(SpendingError):
        allowance.reserve(Decimal("0.6"))
    allowance.settle(Decimal("0.6"), Decimal("0.1"))
    allowance.reserve(Decimal("0.6"))


def test_prices() -> None:
    assert Price(Decimal("0.15"), Decimal("0.65")).cost(7000, 600) == Decimal("0.00144")
    assert load_prices(ROOT / "config" / "prices.yaml")["deepseek.v3.2"].output == Decimal("1.85")


def test_the_real_cost_table_can_be_read() -> None:
    assert 0 <= Ledger(ROOT / "docs" / "COSTS.md").total() <= 40


def test_the_command_refuses_without_approval(file: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(ROOT)
    monkeypatch.setattr(rag.cli, "COSTS", file)
    for arguments in ([], ["--approve-usd", "0.0001"]):
        result = CliRunner().invoke(rag.cli.app, ["paid", "warmup", *arguments])
        assert result.exit_code == 1
        assert "Left: $40" in result.output
        assert "Stopped" in result.output
    assert file.read_text() == EMPTY
