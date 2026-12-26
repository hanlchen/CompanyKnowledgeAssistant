"""Starts the API with the real AWS services. The laptop and the container both use this."""

import os
from collections.abc import Mapping
from decimal import Decimal
from pathlib import Path
from typing import Any

import boto3
import uvicorn
import yaml
from botocore.config import Config

from rag.api.answers import TableAnswers
from rag.api.app import Services, create_app
from rag.api.cache import CachedModel, TableReplies, is_an_answer
from rag.api.history import TableHistory
from rag.api.limits import TableLimits
from rag.api.login import cognito
from rag.logs import start_logging
from rag.models.bedrock import BedrockChatModel, TitanEmbedder, bedrock_client
from rag.models.spending import Allowance, load_prices
from rag.models.warmup import warm_chat
from rag.search.access import load_users
from rag.search.rerank import TIMEOUT, usable
from rag.search.s3_vectors import S3VectorsIndex

CONFIG = Path("config")
MOST = Decimal("0.50")
"""The most one server may spend before it is started again. The table also limits each day."""


def make_services(
    session: boto3.Session,
    settings: Mapping[str, Any],
    allowance: Allowance,
    issuer: str,
    client_id: str,
) -> Services:
    """Also warms up the model, so that the first question isn't slow."""
    models, place = settings["models"], settings["search"]
    prices, answerer = load_prices(CONFIG / "prices.yaml"), models["answer"]

    def model(timeout: float) -> BedrockChatModel:
        return BedrockChatModel(
            answerer,
            client=bedrock_client(session, timeout),
            price=prices[answerer],
            allowance=allowance,
            extra={"reasoning_effort": "none"},
        )

    warm_chat(model(120))
    quick = Config(
        connect_timeout=5,
        read_timeout=5,
        retries={"total_max_attempts": 3},
        max_pool_connections=60,
    )
    embedder = TitanEmbedder(
        models["embedding"],
        client=bedrock_client(session, 5),
        price=prices[models["embedding"]],
        allowance=allowance,
    )
    table, name = session.client("dynamodb", config=quick), settings["table"]
    replies = TableReplies(table, name)
    return Services(
        login=cognito(issuer, client_id),
        users=load_users(CONFIG),
        index=S3VectorsIndex(
            session.client("s3vectors", config=quick), place["bucket"], place["index"]
        ),
        embed=embedder.embed,
        reranker=CachedModel(model(TIMEOUT), answerer, replies, usable),
        model=CachedModel(model(20), answerer, replies, is_an_answer),
        price=prices[answerer],
        limits=TableLimits(table, name),
        answers=TableAnswers(table, name),
        history=TableHistory(table, name),
    )


def main() -> None:
    """In the container. AWS gives it the rights of its own role, so there is no profile."""
    start_logging()
    settings = yaml.safe_load((CONFIG / "settings.yaml").read_text())
    session = boto3.Session(region_name=settings["region"])
    issuer, client_id = os.environ["RAG_LOGIN_ISSUER"], os.environ["RAG_LOGIN_CLIENT"]
    services = make_services(session, settings, Allowance(MOST), issuer, client_id)
    # Only the load balancer can reach this port.
    uvicorn.run(create_app(services), host="0.0.0.0", port=8000, log_level="warning")  # noqa: S104


if __name__ == "__main__":
    main()
