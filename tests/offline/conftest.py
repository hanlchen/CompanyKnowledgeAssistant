import json
import socket
from pathlib import Path
from typing import NoReturn

import pytest
from fakes import HashEmbedder, MemoryIndex

from rag.search.interface import Chunk

FIXTURES = Path(__file__).parent.parent / "fixtures"


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Offline tests must never reach AWS or anything else."""

    def refuse(*_: object, **__: object) -> NoReturn:
        raise AssertionError("An offline test tried to use the network")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)


@pytest.fixture(scope="session")
def chunks() -> list[Chunk]:
    rows = json.loads((FIXTURES / "documents.json").read_text())
    return [Chunk(**row | {"allowed_groups": tuple(row["allowed_groups"])}) for row in rows]


@pytest.fixture(scope="session")
def embedder() -> HashEmbedder:
    return HashEmbedder()


@pytest.fixture(scope="session")
def index(chunks: list[Chunk], embedder: HashEmbedder) -> MemoryIndex:
    return MemoryIndex(chunks, embedder)
