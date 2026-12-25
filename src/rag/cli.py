"""The `rag` command."""

import json
from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from importlib.metadata import version
from pathlib import Path
from typing import Annotated, Any

import typer
import yaml

from rag.data.build import build as build_data
from rag.data.chunk import split, tokens
from rag.data.normalize import Document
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
def show(
    document: str,
    chunks: Annotated[
        int | None, typer.Option(help="Show its chunks at this size instead, such as 500.")
    ] = None,
) -> None:
    """Show one document, with its metadata and who may see it."""
    with DOCUMENTS.open() as lines:
        found = next((line for line in lines if f'"doc_id": "{document}"' in line), None)
    if found is None:
        typer.echo("Not in the selected documents.", err=True)
        raise typer.Exit(1)
    if chunks is not None:
        for chunk, _ in split(Document.from_json(found), chunks):
            typer.echo(f"======== {chunk.key}, about {tokens(chunk.text)} tokens\n{chunk.text}\n")
        return
    record = json.loads(found)
    body = record.pop("body")
    for name, value in record.items():
        if name.endswith("_at") and value is not None:
            value = datetime.fromtimestamp(value, UTC).strftime("%Y-%m-%d %H:%M")
        typer.echo(f"{name}: {', '.join(value) if isinstance(value, list) else value}")
    for section in body:
        typer.echo(f"\n--- {section['field']} ---\n" + "\n\n".join(section["parts"]))


evals = typer.Typer(no_args_is_help=True, help="Measure how well the assistant works.")
app.add_typer(evals, name="eval")


DEVELOPMENT = Path("data/eval/dev_100.jsonl")
VECTORS = Path("data/vectors.sqlite")
MANIFEST = Path("data/loaded.sqlite")
REWORDED = Path("data/reworded-several.jsonl")
SIZES = (300, 500, 800)


@evals.command()
def chunks(
    size: int = 500,
    overlap: str = "rules",
    sample: Annotated[
        bool, typer.Option(help="Use the embedded 5% sample, and test vector search too.")
    ] = False,
) -> None:
    """Free: test a chunk size on the laptop with the 100 development questions."""
    from rag.evals.chunk_test import load_documents, run
    from rag.evals.sample import choose
    from rag.evals.scope import evaluation_scope
    from rag.index.embed import VectorStore
    from rag.search.access import load_users

    if overlap not in ("rules", "none", "everywhere"):
        raise typer.BadParameter("Overlap must be rules, none or everywhere")
    documents = load_documents(DOCUMENTS)
    store = None
    if sample:
        seed = yaml.safe_load((CONFIG / "data.yaml").read_text())["seed"]
        documents, store = choose(documents, DEVELOPMENT, seed), VectorStore(VECTORS)
    scope = evaluation_scope(load_users(CONFIG))
    result = run(documents, DEVELOPMENT, scope, size, overlap, store)
    file = Path("results/sample" if sample else "results/chunks") / f"{size}-{overlap}.json"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(result, indent=1) + "\n")
    for name, score in result["scores"].items():
        typer.echo(
            f"{size} {overlap}, {name}: Recall@10 {score['all']['recall']:.3f}, "
            f"MRR@10 {score['all']['mrr']:.3f} on {score['all']['questions']} questions. "
            f"First right document: 1st {score['all']['top_1']:.0%}, "
            f"top 3 {score['all']['top_3']:.0%}, top 5 {score['all']['top_5']:.0%}, "
            f"top 10 {score['all']['top_10']:.0%}."
        )


@evals.command("search")
def eval_search() -> None:
    """Compare the search setups in the real index, with the development questions."""
    import boto3

    from rag.evals.chunk_test import commit
    from rag.evals.scope import evaluation_scope
    from rag.evals.search_run import Kind, read_questions, run
    from rag.index.embed import VectorStore
    from rag.search.access import load_users
    from rag.search.s3_vectors import S3VectorsIndex

    settings = yaml.safe_load((CONFIG / "settings.yaml").read_text())
    session = boto3.Session(profile_name=settings["profile"], region_name=settings["region"])
    place = settings["search"]
    index = S3VectorsIndex(session.client("s3vectors"), place["bucket"], place["index"])
    scope = evaluation_scope(load_users(CONFIG))
    questions, store = read_questions(DEVELOPMENT), VectorStore(VECTORS)
    if store.missing(question["question"] for question in questions):
        typer.echo("The questions aren't embedded yet.", err=True)
        raise typer.Exit(1)
    documents = len(_documents(False))
    kinds: tuple[Kind, ...] = ("keyword", "vector", "hybrid-equal", "hybrid")
    for name in kinds:
        result = {
            "setup": {"where": "S3 Vectors", "search": name, **place},
            "commit": commit(),
            "documents": documents,
        } | run(index, scope, questions, name, store.get)
        output = Path("results/search") / f"{name}-100.json"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, indent=1) + "\n")
        score, kept = result["all"], result["kept_chunks"]
        typer.echo(
            f"{name}: Recall@10 {score['recall']:.3f}, MRR@10 {score['mrr']:.3f}. "
            f"First right document: 1st {score['top_1']:.0%}, top 3 {score['top_3']:.0%}, "
            f"top 5 {score['top_5']:.0%}, top 10 {score['top_10']:.0%}. "
            f"In 24 chunks {kept['24']['right_documents']:.3f}. "
            f"Median {result['search_seconds']['median']} s."
        )


def _documents(sample: bool) -> list[Document]:
    from rag.evals.chunk_test import load_documents
    from rag.evals.sample import choose

    documents = load_documents(DOCUMENTS)
    if not sample:
        return documents
    seed = yaml.safe_load((CONFIG / "data.yaml").read_text())["seed"]
    return choose(documents, DEVELOPMENT, seed)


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


@paid.command()
def embed_sample(approve_usd: Approval = None) -> None:
    """Embed 5% of the documents at three chunk sizes, and the development questions."""
    import boto3

    from rag.evals.chunk_test import checked_chunks, load_documents
    from rag.evals.sample import choose
    from rag.index.embed import VectorStore, embed_all, estimate
    from rag.models.bedrock import TitanEmbedder, bedrock_client

    settings = yaml.safe_load((CONFIG / "settings.yaml").read_text())
    seed = yaml.safe_load((CONFIG / "data.yaml").read_text())["seed"]
    documents = choose(load_documents(DOCUMENTS), DEVELOPMENT, seed)
    texts = [json.loads(line)["question"] for line in DEVELOPMENT.read_text().splitlines()]
    texts += [c.text for size in SIZES for c in checked_chunks(documents, size, "rules")]
    model = settings["models"]["embedding"]
    price = load_prices(CONFIG / "prices.yaml")[model]
    store = VectorStore(VECTORS)
    missing = store.missing(texts)
    typer.echo(f"{len(documents)} documents, {len(missing)} texts to embed.")

    def job(allowance: Allowance) -> bool:
        session = boto3.Session(profile_name=settings["profile"], region_name=settings["region"])
        client = bedrock_client(session, timeout=30)
        embedder = TitanEmbedder(model, client=client, price=price, allowance=allowance)
        return embed_all(texts, store, embedder, typer.echo)

    _run_paid("Embed the 5% sample", estimate(missing, price), approve_usd, job)


@paid.command()
def embed(approve_usd: Approval = None) -> None:
    """Embed every chunk that isn't embedded yet. Run it again to continue after a stop."""
    import boto3

    from rag.evals.chunk_test import checked_chunks
    from rag.index.embed import VectorStore, embed_all, estimate
    from rag.models.bedrock import TitanEmbedder, bedrock_client

    settings = yaml.safe_load((CONFIG / "settings.yaml").read_text())
    place, model = settings["search"], settings["models"]["embedding"]
    chunks = checked_chunks(_documents(False), place["chunk_tokens"], place["overlap"])
    texts = [chunk.text for chunk in chunks]
    price = load_prices(CONFIG / "prices.yaml")[model]
    store = VectorStore(VECTORS)
    missing = store.missing(texts)
    typer.echo(f"{len(texts)} chunks, {len(missing)} to embed.")

    def job(allowance: Allowance) -> bool:
        session = boto3.Session(profile_name=settings["profile"], region_name=settings["region"])
        client = bedrock_client(session, timeout=30)
        embedder = TitanEmbedder(model, client=client, price=price, allowance=allowance)
        return embed_all(texts, store, embedder, typer.echo)

    _run_paid("Embed all chunks", estimate(missing, price), approve_usd, job)


@paid.command("load")
def load_index(
    approve_usd: Approval = None,
    sample: Annotated[bool, typer.Option(help="Load only the 5% sample.")] = False,
) -> None:
    """Load the embedded chunks into the search index, then compare the index with them."""
    import boto3

    from rag.evals.chunk_test import checked_chunks
    from rag.index.embed import VectorStore
    from rag.index.load import Manifest, estimate, load

    settings = yaml.safe_load((CONFIG / "settings.yaml").read_text())
    place = settings["search"]
    prices = yaml.safe_load((CONFIG / "prices.yaml").read_text())
    per_gigabyte = Decimal(str(prices["s3_vectors"]["written_per_gb"]))
    chunks = checked_chunks(_documents(sample), place["chunk_tokens"], place["overlap"])
    store, manifest = VectorStore(VECTORS), Manifest(MANIFEST, place["index"])
    if unembedded := store.missing(chunk.text for chunk in chunks):
        typer.echo(f"{len(unembedded)} chunks aren't embedded yet.", err=True)
        raise typer.Exit(1)
    missing = manifest.missing(chunks)
    typer.echo(f"{len(chunks)} chunks, {len(missing)} to load into {place['index']}.")

    def job(allowance: Allowance) -> bool:
        session = boto3.Session(profile_name=settings["profile"], region_name=settings["region"])
        return load(
            chunks,
            store,
            manifest,
            session.client("s3vectors"),
            place["bucket"],
            place["index"],
            allowance,
            per_gigabyte,
            typer.echo,
        )

    what = "Load the 5% sample" if sample else "Load all chunks"
    _run_paid(what, estimate(missing, per_gigabyte), approve_usd, job)


@paid.command("pick")
def pick_documents(
    approve_usd: Approval = None,
    questions: Annotated[int, typer.Option(min=1, max=100, help="How many questions.")] = 10,
) -> None:
    """Experiment: the answer model picks 10 of 20 documents. Shows the time and the score."""
    from concurrent.futures import ThreadPoolExecutor
    from statistics import median
    from time import perf_counter

    import boto3
    from pydantic import ValidationError

    from rag.evals.scope import evaluation_scope
    from rag.evals.search_metrics import average
    from rag.evals.search_run import read_questions
    from rag.index.embed import VectorStore
    from rag.models.bedrock import BedrockChatModel, bedrock_client
    from rag.models.interface import ModelUnavailableError
    from rag.models.spending import round_up
    from rag.search.access import load_users
    from rag.search.interface import Chunk
    from rag.search.pick import CANDIDATES, DEPTH, candidates, most_cost, pick, prompt, reorder
    from rag.search.s3_vectors import S3VectorsIndex
    from rag.search.search import search

    settings = yaml.safe_load((CONFIG / "settings.yaml").read_text())
    session = boto3.Session(profile_name=settings["profile"], region_name=settings["region"])
    place, name = settings["search"], settings["models"]["answer"]
    price = load_prices(CONFIG / "prices.yaml")[name]
    index = S3VectorsIndex(session.client("s3vectors"), place["bucket"], place["index"])
    scope, store = evaluation_scope(load_users(CONFIG)), VectorStore(VECTORS)
    asked = [q for q in read_questions(DEVELOPMENT) if q["expected_doc_ids"]][:questions]
    found = []
    for question in asked:
        text = question["question"]
        words = search(index, scope, text=text, limit=DEPTH)
        found.append(candidates(words, search(index, scope, vector=store.get(text), limit=DEPTH)))
    versions = {"full passages": None}
    prompts = {
        label: [prompt(q["question"], c, longest) for q, c in zip(asked, found, strict=True)]
        for label, longest in versions.items()
    }
    costs = [most_cost(text, price) for texts in prompts.values() for text in texts]

    def job(allowance: Allowance) -> bool:
        client = bedrock_client(session, timeout=60)
        extra = {"reasoning_effort": "none"}
        model = BedrockChatModel(name, client=client, price=price, allowance=allowance, extra=extra)

        def one(item: tuple[dict[str, Any], list[Chunk], str]) -> dict[str, Any]:
            question, chunks, text = item
            before = [chunk.doc_id for chunk in chunks]
            row = {
                "question_id": question["question_id"],
                "question_type": question["question_type"],
                "expected": question["expected_doc_ids"],
                "search_order": before,
            }
            start = perf_counter()
            try:
                reply = pick(model, text)
                row["seconds"] = round(perf_counter() - start, 2)
                row["tokens"] = [reply.input_tokens, reply.output_tokens]
                row["order"], row["picked"] = reorder(reply.text, chunks)
            except (ModelUnavailableError, ValidationError) as error:
                # The chatbot would use the search order here, so the score does too.
                row |= {"order": before, "picked": 0, "error": type(error).__name__}
            return row

        def score(rows: list[dict[str, Any]], order: str) -> str:
            result = average([(row[order], row["expected"]) for row in rows])
            return f"Recall@10 {result.recall:.3f}, MRR@10 {result.mrr:.3f}, 1st {result.top_1:.0%}"

        result, failed = {}, 0
        for label, texts in prompts.items():
            with ThreadPoolExecutor(4) as pool:
                rows = list(pool.map(one, zip(asked, found, texts, strict=True)))
            result[label] = rows
            failed += sum("error" in row for row in rows)
            times = [row["seconds"] for row in rows if "seconds" in row]
            typer.echo(
                f"{label}: search order {score(rows, 'search_order')}. "
                f"After picking {score(rows, 'order')}. "
                f"Median {median(times):.2f} s, slowest {max(times):.2f} s. "
                f"Picked {median(row['picked'] for row in rows)}, "
                f"{sum('error' in row for row in rows)} errors."
            )
            file = Path("results/experiments") / f"pick-{len(asked)}-top{CANDIDATES}.json"
            file.write_text(json.dumps({"model": name, "versions": result}, indent=1) + "\n")
        return failed == 0

    what = f"Try Nemotron as a reranker, top {CANDIDATES}, {len(asked)} questions"
    _run_paid(what, round_up(sum(costs, Decimal(0))), approve_usd, job)


@paid.command("reword")
def reword_questions(approve_usd: Approval = None) -> None:
    """Experiment: reword the development questions in several ways, and embed them."""
    import boto3

    from rag.index.embed import VectorStore
    from rag.models.bedrock import BedrockChatModel, TitanEmbedder, bedrock_client
    from rag.search.reword import estimate, reword_all, saved, texts

    settings = yaml.safe_load((CONFIG / "settings.yaml").read_text())
    prices, models = load_prices(CONFIG / "prices.yaml"), settings["models"]
    questions = [json.loads(line)["question"] for line in DEVELOPMENT.read_text().splitlines()]
    done, store = saved(REWORDED), VectorStore(VECTORS)
    unembedded = set(store.missing(text for row in done.values() for text in texts(row)))
    left = [q for q in questions if q not in done or unembedded & set(texts(done[q]))]
    typer.echo(f"{len(questions)} questions, {len(left)} to do.")
    chat, embedding = models["answer"], models["embedding"]

    def job(allowance: Allowance) -> bool:
        session = boto3.Session(profile_name=settings["profile"], region_name=settings["region"])
        client = bedrock_client(session, timeout=60)
        model = BedrockChatModel(
            chat,
            client=client,
            price=prices[chat],
            allowance=allowance,
            extra={"reasoning_effort": "none"},
        )
        embedder = TitanEmbedder(
            embedding, client=client, price=prices[embedding], allowance=allowance
        )
        return reword_all(left, REWORDED, model, store, embedder, typer.echo)

    cost = estimate(left, prices[chat], prices[embedding])
    _run_paid("Reword the development questions, several ways", cost, approve_usd, job)
