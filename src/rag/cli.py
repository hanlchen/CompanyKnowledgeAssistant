"""The `rag` command."""

import json
from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from importlib.metadata import version
from pathlib import Path
from typing import Annotated, Any, Literal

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
LOGIN = Path(".streamlit/secrets.toml")
CHAT = Path("src/rag/chat/app.py")
CONVERSATIONS = Path("tests/fixtures/conversations.yaml")
NEW_CONVERSATIONS = Path("tests/fixtures/conversations_new.yaml")
CHAT_LOG = Path("data/logs/chat.jsonl")
CHAT_SESSION = Decimal("0.50")
"""The most one local chat session may cost."""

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


@app.command()
def stats() -> None:
    """Show the speed, cost, failures and ratings of the chat on this laptop. Free."""
    from rag.stats import read_log, show, summary

    if not CHAT_LOG.exists():
        typer.echo("Nobody has used the chat yet.")
        return
    typer.echo(show(summary(read_log(CHAT_LOG.read_text().splitlines()))))


def _index_setup() -> tuple[Any, ...]:
    """The chunks of today, the AWS session and what the index holds now."""
    import boto3

    from rag.evals.chunk_test import checked_chunks
    from rag.index.load import Manifest, listed

    settings = yaml.safe_load((CONFIG / "settings.yaml").read_text())
    place = settings["search"]
    chunks = checked_chunks(_documents(False), place["chunk_tokens"], place["overlap"])
    session = boto3.Session(profile_name=settings["profile"], region_name=settings["region"])
    client = session.client("s3vectors")
    found = listed(client, place["bucket"], place["index"])
    manifest = Manifest(MANIFEST, place["index"])
    manifest.forget(sorted(manifest.keys() - found.keys()))
    return settings, chunks, session, client, found, manifest


Many = Annotated[bool, typer.Option(help="Allow removing over 10% of the documents.")]


@app.command()
def sync(many: Many = False) -> None:
    """Remove documents that are gone or that somebody lost access to. Free."""
    from rag.index.sync import TooManyError, check_size, compare, document_of, remove

    settings, chunks, _, client, found, manifest = _index_setup()
    place, changes = settings["search"], compare(chunks, found)
    try:
        if not many:
            check_size(changes, found)
    except TooManyError as error:
        typer.echo(f"Stopped: {error}. Check the data, or add --many.", err=True)
        raise typer.Exit(1) from None
    remove(changes.lost, manifest, client, place["bucket"], place["index"])
    lost, edited = set(changes.lost), set(changes.edited)
    waiting = {c.doc_id for c in manifest.missing(chunks)} | {document_of(k) for k in edited}
    typer.echo(f"Removed {len({document_of(key) for key in lost})} documents.")
    typer.echo(f"{len(waiting)} new or changed documents wait for `rag paid sync`.")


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


def _save_search(
    name: str, place: dict[str, Any], documents: int, result: dict[str, Any], count: int = 100
) -> None:
    from rag.evals.chunk_test import commit

    setup = {"where": "S3 Vectors", "search": name, **place}
    result = {"setup": setup, "commit": commit(), "documents": documents} | result
    output = Path("results/search") / f"{name}-{count}.json"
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
def eval_search(
    test: Annotated[bool, typer.Option(help="Use the 400 held-back questions. Once only.")] = False,
) -> None:
    """Compare the search setups in the real index, with the development questions."""
    from rag.evals import final
    from rag.evals.search_run import Kind, run

    file = final.QUESTIONS if test else DEVELOPMENT
    settings, _, index, scope, questions, store = _search_setup(file)
    documents = len(_documents(False))
    kinds: tuple[Kind, ...] = ("keyword", "vector", "hybrid-equal", "hybrid")
    if test:
        kinds = ("keyword", "vector", "hybrid")
    for name in kinds:
        result = run(index, scope, questions, name, store.get)
        if test:
            result = final.totals(result)
        _save_search(name, settings["search"], documents, result, len(questions))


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


@paid.command("embed-test")
def embed_test(approve_usd: Approval = None) -> None:
    """Embed the 400 held-back questions."""
    import boto3

    from rag.evals import final
    from rag.evals.search_run import read_questions
    from rag.index.embed import VectorStore, embed_all, estimate
    from rag.models.bedrock import TitanEmbedder, bedrock_client

    settings = yaml.safe_load((CONFIG / "settings.yaml").read_text())
    model = settings["models"]["embedding"]
    price = load_prices(CONFIG / "prices.yaml")[model]
    texts = [question["question"] for question in read_questions(final.QUESTIONS)]
    store = VectorStore(VECTORS)

    def job(allowance: Allowance) -> bool:
        session = boto3.Session(profile_name=settings["profile"], region_name=settings["region"])
        client = bedrock_client(session, timeout=30)
        embedder = TitanEmbedder(model, client=client, price=price, allowance=allowance)
        return embed_all(texts, store, embedder, typer.echo)

    _run_paid("Embed the test questions", estimate(store.missing(texts), price), approve_usd, job)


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


@paid.command("sync")
def paid_sync(approve_usd: Approval = None) -> None:
    """Embed and load new and changed documents. Run `rag sync` first."""
    from rag.index import embed, load
    from rag.index.sync import compare, document_of, remove
    from rag.models.bedrock import TitanEmbedder, bedrock_client

    settings, chunks, session, client, found, manifest = _index_setup()
    place, model = settings["search"], settings["models"]["embedding"]
    changes = compare(chunks, found)
    if changes.lost:
        typer.echo("Some documents have to be removed first. Run `rag sync`.", err=True)
        raise typer.Exit(1)
    prices = yaml.safe_load((CONFIG / "prices.yaml").read_text())
    per_gigabyte = Decimal(str(prices["s3_vectors"]["written_per_gb"]))
    price = load_prices(CONFIG / "prices.yaml")[model]
    edited = {document_of(key) for key in changes.edited}
    unloaded = {chunk.key for chunk in manifest.missing(chunks)}
    todo = [chunk for chunk in chunks if chunk.doc_id in edited or chunk.key in unloaded]
    store = embed.VectorStore(VECTORS)
    texts = store.missing(chunk.text for chunk in todo)
    typer.echo(f"{len(todo)} chunks to load, {len(texts)} of them to embed first.")

    def job(allowance: Allowance) -> bool:
        bedrock = bedrock_client(session, timeout=30)
        embedder = TitanEmbedder(model, client=bedrock, price=price, allowance=allowance)
        if not embed.embed_all(texts, store, embedder, typer.echo):
            return False
        bucket, index = place["bucket"], place["index"]
        remove(changes.edited, manifest, client, bucket, index)
        return load.load(
            chunks, store, manifest, client, bucket, index, allowance, per_gigabyte, typer.echo
        )

    most = embed.estimate(texts, price) + load.estimate(todo, per_gigabyte)
    _run_paid(f"Re-sync {len(todo)} chunks", most, approve_usd, job)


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
) -> Any:  # noqa: ANN401
    from rag.models.bedrock import BedrockChatModel, bedrock_client

    name = settings["models"]["answer"]
    return BedrockChatModel(
        name,
        client=bedrock_client(session, timeout),
        price=load_prices(CONFIG / "prices.yaml")[name],
        allowance=allowance,
        extra={"reasoning_effort": "none"},
    )


QuestionSet = Annotated[
    Literal["starter", "dev", "test"],
    typer.Option("--questions", help="20 starter, 100 development or 400 held back."),
]
RunName = Annotated[str, typer.Option(help="Name of the result files in results/answers.")]
SETS = {"starter": STARTER, "dev": DEVELOPMENT, "test": Path("data/eval/test_400.jsonl")}


def _answer_folder(name: str) -> Path:
    """The answers to the held-back questions stay out of Git."""
    from rag.evals import final

    return final.PRIVATE if name == final.NAME else ANSWERS


@paid.command("answer")
def answer_questions(
    approve_usd: Approval = None,
    questions_from: QuestionSet = "dev",
    name: RunName = "dev",
    keyword_only: Annotated[bool, typer.Option(help="The simple setup we compare with.")] = False,
) -> None:
    """Answer a set of questions, and write a sheet to mark. Gives no scores."""
    from rag.evals import final
    from rag.evals.answer_run import answer_all, answer_one, likely_answer_cost, save, sheet
    from rag.evals.chunk_test import checked_chunks, commit
    from rag.models.spending import round_up
    from rag.search.rerank import TIMEOUT
    from rag.search.search import KEPT, hybrid

    if (questions_from == "test") != (name == final.NAME):
        raise typer.BadParameter(f"The held-back questions go with the name {final.NAME}")
    settings, session, index, scope, questions, store = _search_setup(SETS[questions_from])
    folder, every, old = _answer_folder(name), questions, []
    if questions_from == "test" and (folder / f"{name}.json").exists():
        old = json.loads((folder / f"{name}.json").read_text())["answers"]
        questions = final.unanswered(every, old)
        if not questions:
            typer.echo(
                "The held-back questions are already answered. They run only once.", err=True
            )
            raise typer.Exit(1)
    price = load_prices(CONFIG / "prices.yaml")[settings["models"]["answer"]]
    place = settings["search"]
    everything = checked_chunks(_documents(False), place["chunk_tokens"], place["overlap"])
    longest = max(everything, key=lambda chunk: len(chunk.text.encode()))
    total = Decimal(0)
    for question in questions:
        text = question["question"]
        hits = hybrid(index, scope, text, store.get(text))
        total += likely_answer_cost(text, hits, longest, KEPT, price)

    def job(allowance: Allowance) -> bool:
        reranker = _answer_model(settings, session, allowance, TIMEOUT)
        model = _answer_model(settings, session, allowance, 20)

        def one(question: dict[str, Any]) -> dict[str, Any]:
            return answer_one(
                question, index, scope, store.get, reranker, model, price, KEPT, keyword_only
            )

        rows = final.merge(every, old, answer_all(questions, one))
        setup = {
            "commit": commit(),
            "documents": len(_documents(False)),
            "index": settings["search"]["index"],
            "models": settings["models"],
            "chunks": KEPT,
            "questions": questions_from,
            "keyword_only": keyword_only,
        }
        save(folder / f"{name}.json", {"setup": setup, "answers": rows})
        save(folder / f"{name}.md", sheet(every, rows))
        failed = sum("error" in row for row in rows)
        typer.echo(f"{len(rows)} questions, {failed} errors. See {folder}/{name}.md.")
        return failed == 0

    what = f"Answer {len(questions)} questions: {name}"
    _run_paid(what, round_up(total), approve_usd, job)


@paid.command("follow-ups")
def follow_ups(
    approve_usd: Approval = None,
    name: RunName = "follow-ups",
    new: Annotated[bool, typer.Option(help="Hold the second set of conversations.")] = False,
) -> None:
    """Hold the test conversations and mark the answers."""
    from rag.answer.followup import LONGEST_ANSWER, TURNS
    from rag.evals.answer_run import AT_ONCE, answer_one, likely_answer_cost, save
    from rag.evals.chunk_test import checked_chunks, commit
    from rag.evals.follow_ups import hold, summary
    from rag.models.bedrock import TitanEmbedder, bedrock_client
    from rag.models.spending import round_up
    from rag.search.interface import SearchHit
    from rag.search.rerank import TIMEOUT
    from rag.search.search import DOCUMENTS as RANKED
    from rag.search.search import KEPT, hybrid

    settings, session, index, scope, _, store = _search_setup(STARTER)
    prices = load_prices(CONFIG / "prices.yaml")
    price, embedding = prices[settings["models"]["answer"]], settings["models"]["embedding"]
    conversations = yaml.safe_load((NEW_CONVERSATIONS if new else CONVERSATIONS).read_text())
    turns = [turn for conversation in conversations for turn in conversation["turns"]]
    place = settings["search"]
    everything = checked_chunks(_documents(False), place["chunk_tokens"], place["overlap"])
    longest = max(everything, key=lambda chunk: len(chunk.text.encode()))
    ranked = [SearchHit(chunk, 0) for chunk in everything if chunk.key.endswith("#0001")][:RANKED]
    # The rewrite sees at most this many characters of earlier turns.
    earlier = "x" * TURNS * LONGEST_ANSWER
    total = sum(
        (likely_answer_cost(turn["ask"] + earlier, ranked, longest, KEPT, price) for turn in turns),
        Decimal(0),
    )

    def job(allowance: Allowance) -> bool:
        from concurrent.futures import ThreadPoolExecutor

        client = bedrock_client(session, 30)
        titan = TitanEmbedder(
            embedding, client=client, price=prices[embedding], allowance=allowance
        )

        def embed(text: str) -> Any:  # noqa: ANN401
            if store.missing([text]):
                store.save(text, titan.embed(text))
            return store.get(text)

        def found(text: str) -> list[str]:
            return [hit.chunk.doc_id for hit in hybrid(index, scope, text, embed(text))]

        reranker = _answer_model(settings, session, allowance, TIMEOUT)
        model = _answer_model(settings, session, allowance, 20)

        def answer(question: dict[str, Any]) -> dict[str, Any]:
            return answer_one(question, index, scope, embed, reranker, model, price, KEPT)

        with ThreadPoolExecutor(AT_ONCE) as pool:
            held = pool.map(lambda c: hold(c, answer, reranker, price, found), conversations)
            rows = [row for conversation in held for row in conversation]
        result = summary(rows)
        setup = {"commit": commit(), "models": settings["models"], "chunks": KEPT}
        save(ANSWERS / f"{name}.json", {"setup": setup, "all": result, "answers": rows})
        typer.echo(json.dumps(result, indent=1))
        return result["errors"] == 0

    _run_paid(f"Hold {len(conversations)} conversations: {name}", round_up(total), approve_usd, job)


@paid.command("judge")
def judge_answers(approve_usd: Approval = None, name: RunName = "dev") -> None:
    """Score saved answers."""
    import boto3

    from rag.evals.answer_run import AT_ONCE, likely_judge_cost, save, score_one, sheet, summary
    from rag.evals.chunk_test import checked_chunks
    from rag.evals.search_run import read_questions
    from rag.models.bedrock import BedrockChatModel, bedrock_client

    settings = yaml.safe_load((CONFIG / "settings.yaml").read_text())
    judge, place = settings["models"]["judge"], settings["search"]
    price = load_prices(CONFIG / "prices.yaml")[judge]
    folder = _answer_folder(name)
    saved = json.loads((folder / f"{name}.json").read_text())
    questions = read_questions(SETS[saved["setup"].get("questions", "starter")])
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
        model = BedrockChatModel(judge, client=client, price=price, allowance=allowance)
        with ThreadPoolExecutor(AT_ONCE) as pool:
            scores = list(
                pool.map(lambda p: score_one(*p, texts, model), zip(questions, rows, strict=True))
            )
        result = summary(questions, rows, scores)
        content = {"setup": saved["setup"], "all": result, "scores": scores}
        save(folder / f"{name}-scores.json", content)
        save(folder / f"{name}-scored.md", sheet(questions, rows, scores))
        if folder != ANSWERS:
            save(ANSWERS / f"{name}-scores.json", {"setup": saved["setup"], "all": result})
        typer.echo(json.dumps(result, indent=1))
        return result["not_judged"] == 0

    what = f"Judge {len(rows)} answers: {name}"
    _run_paid(what, likely_judge_cost(questions, rows, texts, price), approve_usd, job)


@paid.command("injection")
def injection_check(approve_usd: Approval = None) -> None:
    """Check that instructions inside made-up documents don't change the answer."""
    import boto3

    from rag.answer.prompt import MAX_OUTPUT, SYSTEM
    from rag.evals.injection import CALLS, check
    from rag.models.spending import round_up

    settings = yaml.safe_load((CONFIG / "settings.yaml").read_text())
    price = load_prices(CONFIG / "prices.yaml")[settings["models"]["answer"]]
    # Every made-up prompt and the output format are far below 5,000 bytes together.
    most = price.cost(2 * len(SYSTEM) + 5000, MAX_OUTPUT) * CALLS

    def job(allowance: Allowance) -> bool:
        session = boto3.Session(profile_name=settings["profile"], region_name=settings["region"])
        return check(_answer_model(settings, session, allowance, 120), typer.echo)

    _run_paid("Instructions inside documents", round_up(most), approve_usd, job)


@paid.command("chat")
def chat(approve_usd: Approval = None) -> None:
    """Run the API and the chat window on this laptop until Ctrl + C."""
    import os
    import signal
    import subprocess
    import sys
    import tomllib

    import boto3
    import uvicorn

    from rag.api.app import create_app
    from rag.api.serve import make_services
    from rag.logs import start_logging

    if not LOGIN.exists():
        typer.echo("Run infra/base/write_login_file.sh first. See docs/AWS_SETUP.md.", err=True)
        raise typer.Exit(1)
    login = tomllib.loads(LOGIN.read_text())["auth"]
    issuer = login["server_metadata_url"].removesuffix("/.well-known/openid-configuration")
    settings = yaml.safe_load((CONFIG / "settings.yaml").read_text())

    def job(allowance: Allowance) -> bool:
        session = boto3.Session(profile_name=settings["profile"], region_name=settings["region"])
        typer.echo("Warming up the model. This can take a minute or two.")
        services = make_services(session, settings, allowance, issuer, login["client_id"])
        start_logging(CHAT_LOG)
        # The chat gets nothing that could reach AWS, as on AWS itself.
        safe = {name: value for name, value in os.environ.items() if not name.startswith("AWS_")}
        window = subprocess.Popen(  # noqa: S603
            [sys.executable, "-m", "streamlit", "run", str(CHAT)],
            env=safe | {"RAG_API_URL": "http://localhost:8000"},
        )
        # Any way of stopping must still record the cost.
        signal.signal(signal.SIGTERM, signal.default_int_handler)
        typer.echo("Open http://localhost:8501. Press Ctrl + C here to stop.")
        try:
            uvicorn.run(create_app(services), host="localhost", port=8000, log_level="warning")
        except KeyboardInterrupt:
            pass
        finally:
            window.terminate()
            window.wait()
        return True

    estimate = min(approve_usd or CHAT_SESSION, CHAT_SESSION)
    _run_paid("Local chat session", estimate, approve_usd, job)
