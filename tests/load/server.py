"""The API with stand-ins that are as slow as the real services. Runs inside the image, free."""

import time
from collections.abc import Sequence
from decimal import Decimal
from pathlib import Path
from typing import Any

import uvicorn
from fakes import LocalLogin, MemoryAnswers, MemoryHistory, MemoryLimits, matches

from rag.api.app import Services, create_app
from rag.models.interface import ModelReply
from rag.models.spending import Price
from rag.search.access import load_users
from rag.search.s3_vectors import S3VectorsIndex

WORDS = "The router restarts twice a day and the team looks at the logs before lunch. " * 26
GOOD = '{"answerable": true, "claims": [{"text": "x", "chunk_ids": ["c1"], "conflict": false}]}'


class SlowSearch:
    """100 chunks of 2,000 characters from 40 documents for every search, like the real index."""

    def query_vectors(self, **query: Any) -> dict[str, Any]:  # noqa: ANN401
        time.sleep(0.12)
        documents = [f"d{n}" for n in range(40)]
        documents = [
            doc_id
            for doc_id in documents
            if matches(query["filter"], {"doc_id": doc_id, "allowed_groups": ("company",)})
        ]
        return {
            "vectors": [
                {
                    "key": f"{documents[n % len(documents)]}#{n:04}",
                    "distance": n / 100,
                    "scores": {"bm25Scores": [{"score": 1.0}], "fused": 0.1},
                    "metadata": {
                        "text": WORDS,
                        "title": "t",
                        "doc_id": documents[n % len(documents)],
                    }
                    | {"source": "slack", "container": "c", "allowed_groups": ["company"]},
                }
                for n in range(query["topK"])
            ]
        }


class SlowModel:
    def __init__(self, seconds: float, reply: str) -> None:
        self._seconds, self._reply = seconds, reply

    def complete(self, **_: Any) -> ModelReply:  # noqa: ANN401
        time.sleep(self._seconds)
        return ModelReply(self._reply, 10_000, 50)


def embed(_: str) -> Sequence[float]:
    time.sleep(0.1)
    return [0.1] * 1024


login = LocalLogin()
Path("/tmp/token").write_text(login.issue("sales", ["sales"]))  # noqa: S108
services = Services(
    login=login,
    users=load_users(Path("config")),
    index=S3VectorsIndex(SlowSearch(), "b", "i"),
    embed=embed,
    reranker=SlowModel(0.7, '{"best": [1, 2, 3]}'),
    model=SlowModel(1.1, GOOD),
    price=Price(Decimal("0.15"), Decimal("0.65")),
    limits=MemoryLimits(10**9),
    answers=MemoryAnswers(),
    history=MemoryHistory(),
)
uvicorn.run(create_app(services), host="0.0.0.0", port=8000, log_level="warning")  # noqa: S104
