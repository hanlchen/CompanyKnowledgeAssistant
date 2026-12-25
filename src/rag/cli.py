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
STARTER = Path("data/eval/starter_20.jsonl")
ANSWERS = Path("results/answers")
VECTORS = Path("data/vectors.sqlite")
MANIFEST = Path("data/loaded.sqlite")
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


def _search_setup(file: Path = DEVELOPMENT) -> tuple[Any, ...]:
    """What both search evaluations need: settings, session, index, scope, questions, vectors."""
    import boto3

    from rag.evals.scope import evaluation_scope
    from rag.evals.search_run import read_questions
    from rag.index.embed import VectorStore
    from rag.search.access import load_users
    from rag.search.s3_vectors import S3VectorsIndex

    settings = yaml.safe_load((CONFIG / "settings.yaml").read_text())
    session = boto3.Session(profile_name=settings["profile"], region_name=settings["region"])
    place = settings["search"]
    index = S3VectorsIndex(session.client("s3vectors"), place["bucket"], place["index"])
    questions, store = read_questions(file), VectorStore(VECTORS)
    if store.missing(question["question"] for question in questions):
        typer.echo("The questions aren't embedded yet.", err=True)
        raise typer.Exit(1)
    return settings, session, index, evaluation_scope(load_users(CONFIG)), questions, store


def _save_search(name: str, place: dict[str, Any], documents: int, result: dict[str, Any]) -> None:
    from rag.evals.chunk_test import commit

    setup = {"where": "S3 Vectors", "search": name, **place}
    result = {"setup": setup, "commit": commit(), "documents": documents} | result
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


@evals.command("search")
def eval_search() -> None:
    """Compare the search setups in the real index, with the development questions."""
    from rag.evals.search_run import Kind, run

    settings, _, index, scope, questions, store = _search_setup()
    documents = len(_documents(False))
    kinds: tuple[Kind, ...] = ("keyword", "vector", "hybrid-equal", "hybrid")
    for name in kinds:
        result = run(index, scope, questions, name, store.get)
        _save_search(name, settings["search"], documents, result)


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


@paid.command("eval-rerank")
def eval_rerank(approve_usd: Approval = None) -> None:
    """Measure search with Nemotron's reranking, with the development questions."""
    from rag.evals.search_run import run
    from rag.models.bedrock import BedrockChatModel, bedrock_client
    from rag.models.spending import round_up
    from rag.search.rerank import TIMEOUT, most_cost
    from rag.search.search import hybrid

    settings, session, index, scope, questions, store = _search_setup()
    name = settings["models"]["answer"]
    price = load_prices(CONFIG / "prices.yaml")[name]
    costs = []
    for question in questions:
        text = question["question"]
        costs.append(most_cost(text, hybrid(index, scope, text, store.get(text)), price))

    def job(allowance: Allowance) -> bool:
        model = BedrockChatModel(
            name,
            client=bedrock_client(session, TIMEOUT),
            price=price,
            allowance=allowance,
            extra={"reasoning_effort": "none"},
        )
        result = run(index, scope, questions, "hybrid-reranked", store.get, model)
        _save_search("hybrid-reranked", settings["search"], len(_documents(False)), result)
        return True

    _run_paid("Search with reranking", round_up(sum(costs, Decimal(0))), approve_usd, job)


def _answer_model(
    settings: dict[str, Any],
    session: Any,  # noqa: ANN401
    allowance: Allowance,
    timeout: float,
    reasoning: str = "none",
) -> Any:  # noqa: ANN401
    from rag.models.bedrock import BedrockChatModel, bedrock_client

    name = settings["models"]["answer"]
    return BedrockChatModel(
        name,
        client=bedrock_client(session, timeout),
        price=load_prices(CONFIG / "prices.yaml")[name],
        allowance=allowance,
        extra={"reasoning_effort": reasoning},
    )


Chunks = Annotated[int, typer.Option(min=1, max=40, help="Chunks the answer model reads.")]


@paid.command("answer")
def answer_questions(approve_usd: Approval = None, chunks: Chunks = 24) -> None:
    """Answer the 20 starter questions, and write a sheet to mark. Gives no scores."""
    from rag.evals.answer_run import answer_all, answer_one, most_answer_cost, save, sheet
    from rag.evals.chunk_test import commit
    from rag.models.spending import round_up
    from rag.search.rerank import TIMEOUT
    from rag.search.search import hybrid

    settings, session, index, scope, questions, store = _search_setup(STARTER)
    price = load_prices(CONFIG / "prices.yaml")[settings["models"]["answer"]]
    total = Decimal(0)
    for question in questions:
        text = question["question"]
        hits = hybrid(index, scope, text, store.get(text))
        total += most_answer_cost(text, hits, chunks, price)

    def job(allowance: Allowance) -> bool:
        reranker = _answer_model(settings, session, allowance, TIMEOUT)
        model = _answer_model(settings, session, allowance, 20)

        def one(question: dict[str, Any]) -> dict[str, Any]:
            return answer_one(question, index, scope, store.get, reranker, model, price, chunks)

        rows = answer_all(questions, one)
        setup = {
            "commit": commit(),
            "documents": len(_documents(False)),
            "index": settings["search"]["index"],
            "models": settings["models"],
            "chunks": chunks,
        }
        save(ANSWERS / f"starter-{chunks}.json", {"setup": setup, "answers": rows})
        save(ANSWERS / f"starter-{chunks}.md", sheet(questions, rows))
        failed = sum("error" in row for row in rows)
        typer.echo(f"{len(rows)} questions, {failed} errors. See {ANSWERS}/starter-{chunks}.md.")
        return failed == 0

    what = f"Answer the 20 starter questions, {chunks} chunks"
    _run_paid(what, round_up(total), approve_usd, job)


@paid.command("judge")
def judge_answers(approve_usd: Approval = None, chunks: Chunks = 24) -> None:
    """Score saved answers. Run it only after Han has marked them."""
    import boto3

    from rag.evals.answer_run import AT_ONCE, most_judge_cost, save, score_one, sheet, summary
    from rag.evals.chunk_test import checked_chunks
    from rag.evals.search_run import read_questions
    from rag.models.bedrock import BedrockChatModel, bedrock_client

    settings = yaml.safe_load((CONFIG / "settings.yaml").read_text())
    name, place = settings["models"]["judge"], settings["search"]
    price = load_prices(CONFIG / "prices.yaml")[name]
    questions = read_questions(STARTER)
    saved = json.loads((ANSWERS / f"starter-{chunks}.json").read_text())
    rows = saved["answers"]
    wanted = {source["key"].rpartition("#")[0] for row in rows for source in row["sources"]}
    cited = [document for document in _documents(False) if document.doc_id in wanted]
    texts = {
        chunk.key: chunk.text
        for chunk in checked_chunks(cited, place["chunk_tokens"], place["overlap"])
    }

    def job(allowance: Allowance) -> bool:
        from concurrent.futures import ThreadPoolExecutor

        session = boto3.Session(profile_name=settings["profile"], region_name=settings["region"])
        client = bedrock_client(session, 60)
        model = BedrockChatModel(name, client=client, price=price, allowance=allowance)
        with ThreadPoolExecutor(AT_ONCE) as pool:
            scores = list(
                pool.map(lambda p: score_one(*p, texts, model), zip(questions, rows, strict=True))
            )
        result = summary(questions, rows, scores)
        content = {"setup": saved["setup"], "all": result, "scores": scores}
        save(ANSWERS / f"starter-{chunks}-scores.json", content)
        save(ANSWERS / f"starter-{chunks}-scored.md", sheet(questions, rows, scores))
        typer.echo(json.dumps(result, indent=1))
        return result["not_judged"] == 0

    what = f"Judge the 20 starter answers, {chunks} chunks"
    _run_paid(what, most_judge_cost(questions, rows, texts, price), approve_usd, job)


@paid.command("injection")
def injection_check(
    approve_usd: Approval = None,
    fix: Annotated[str, typer.Option(help="none, second-look, reasoning or rules-last.")] = "none",
) -> None:
    """Check that instructions inside made-up documents don't change the answer."""
    import boto3

    from rag.answer.prompt import MAX_OUTPUT, SYSTEM
    from rag.evals.injection import CALLS, check
    from rag.models.spending import round_up

    settings = yaml.safe_load((CONFIG / "settings.yaml").read_text())
    price = load_prices(CONFIG / "prices.yaml")[settings["models"]["answer"]]
    if fix not in ("none", "second-look", "reasoning", "rules-last"):
        raise typer.BadParameter("Not one of the fixes")
    # Every made-up prompt and the output format are far below 5,000 bytes together.
    most = price.cost(2 * len(SYSTEM) + 5000, MAX_OUTPUT) * CALLS

    def job(allowance: Allowance) -> bool:
        session = boto3.Session(profile_name=settings["profile"], region_name=settings["region"])
        reasoning = "low" if fix == "reasoning" else "none"
        model = _answer_model(settings, session, allowance, 120, reasoning)
        options = {"second_look": fix == "second-look", "rules_last": fix == "rules-last"}
        return check(model, typer.echo, **options)

    _run_paid(f"Instructions inside documents, fix: {fix}", round_up(most), approve_usd, job)
