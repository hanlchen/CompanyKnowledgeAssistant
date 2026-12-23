"""The `rag` command."""

import json
from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from importlib.metadata import version
from pathlib import Path
from typing import Annotated

import typer
import yaml

from rag.data.build import build as build_data
from rag.models.spending import (
    LIMIT,
    Allowance,
    Ledger,
    SpendingError,
    load_prices,
    paid_run,
)

DOCUMENTS = Path("data/documents.jsonl")
CONFIG = Path("config")
COSTS = Path("docs/COSTS.md")

app = typer.Typer(no_args_is_help=True, add_completion=False)
data = typer.Typer(no_args_is_help=True, help="Select, label and look at documents.")
app.add_typer(data, name="data")
paid = typer.Typer(no_args_is_help=True, help="Commands that cost money. Han approves each run.")
app.add_typer(paid, name="paid")


def _show_version(wanted: bool) -> None:
    if wanted:
        typer.echo(version("company-knowledge-assistant"))
        raise typer.Exit


@app.callback()
def main(
    show_version: Annotated[
        bool,
        typer.Option("--version", callback=_show_version, is_eager=True, help="Show the version."),
    ] = False,
) -> None:
    """Company knowledge assistant. Commands are added stage by stage."""


@data.command()
def build() -> None:
    """Select and label the documents, split the questions, and write the report."""
    typer.echo(build_data(Path("config"), Path("data"), Path("docs/DATA_REPORT.md")))


@data.command()
def show(document: str) -> None:
    """Show one document, with its metadata and who may see it."""
    with DOCUMENTS.open() as lines:
        found = next((line for line in lines if f'"doc_id": "{document}"' in line), None)
    if found is None:
        typer.echo("Not in the selected documents.", err=True)
        raise typer.Exit(1)
    record = json.loads(found)
    body = record.pop("body")
    for name, value in record.items():
        if name.endswith("_at") and value is not None:
            value = datetime.fromtimestamp(value, UTC).strftime("%Y-%m-%d %H:%M")
        typer.echo(f"{name}: {', '.join(value) if isinstance(value, list) else value}")
    for section in body:
        typer.echo(f"\n--- {section['field']} ---\n" + "\n\n".join(section["parts"]))


def _dollars(value: str) -> Decimal:
    try:
        return Decimal(value)
    except InvalidOperation:
        raise typer.BadParameter("This must be an amount in dollars, such as 0.05") from None


Approval = Annotated[
    Decimal | None,
    typer.Option("--approve-usd", parser=_dollars, help="The amount Han approved for this run."),
]


def _run_paid(
    what: str, estimate: Decimal, approved: Decimal | None, job: Callable[[Allowance], bool]
) -> None:
    """Show the cost, then run the job only if it is approved and fits the limit."""
    ledger = Ledger(COSTS)
    settings = yaml.safe_load((CONFIG / "settings.yaml").read_text())
    try:
        spent = ledger.total()
        typer.echo(f"This run: at most ${estimate}. Spent: ${spent}. Left: ${LIMIT - spent}.")
        with paid_run(
            ledger, stage=str(settings["stage"]), what=what, estimate=estimate, approved=approved
        ) as allowance:
            passed = job(allowance)
        typer.echo(f"Cost: ${allowance.spent:.6f}. Spent in total: ${ledger.total()}.")
    except SpendingError as error:
        typer.echo(f"Stopped: {error}.", err=True)
        raise typer.Exit(1) from None
    if not passed:
        raise typer.Exit(1)


@paid.command()
def warmup(
    approve_usd: Approval = None,
    times: Annotated[int, typer.Option(min=1, max=20, help="Repeat the chat calls.")] = 1,
) -> None:
    """Call each model with made-up text, and check that the replies have the right format."""
    import boto3

    from rag.models.bedrock import bedrock_client
    from rag.models.warmup import estimate, warm_up

    settings = yaml.safe_load((CONFIG / "settings.yaml").read_text())
    prices = load_prices(CONFIG / "prices.yaml")
    models = settings["models"]

    def job(allowance: Allowance) -> bool:
        session = boto3.Session(profile_name=settings["profile"], region_name=settings["region"])
        client = bedrock_client(session, timeout=120)
        return warm_up(client, models, prices, allowance, times, typer.echo)

    _run_paid("Model warm-up", estimate(models, prices, times), approve_usd, job)
