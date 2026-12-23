"""These tests use the real AWS project through the rag-dev role. They call no model.

Run them with: uv run pytest tests/contract
"""

import fcntl
import tempfile
from collections.abc import Iterator
from pathlib import Path

import boto3
import pytest
import yaml


@pytest.fixture(scope="session")
def aws() -> boto3.Session:
    file = Path(__file__).parents[2] / "config" / "settings.yaml"
    settings = yaml.safe_load(file.read_text())
    return boto3.Session(profile_name=settings["profile"], region_name=settings["region"])


@pytest.fixture(scope="session", autouse=True)
def one_session_at_a_time() -> Iterator[None]:
    """Two sessions would delete each other's items, because they share one index."""
    with (Path(tempfile.gettempdir()) / "rag-contract-tests.lock").open("w") as file:
        fcntl.flock(file, fcntl.LOCK_EX)
        yield
