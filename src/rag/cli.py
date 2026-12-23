"""The `rag` command."""

import json
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Annotated

import typer

from rag.data.build import build as build_data

DOCUMENTS = Path("data/documents.jsonl")

app = typer.Typer(no_args_is_help=True, add_completion=False)
data = typer.Typer(no_args_is_help=True, help="Select, label and look at documents.")
app.add_typer(data, name="data")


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
