"""These tests use the real AWS project through the rag-dev role. They call no model.

Run them with: uv run pytest tests/contract
"""

from pathlib import Path

import boto3
import pytest
import yaml


@pytest.fixture(scope="session")
def aws() -> boto3.Session:
    file = Path(__file__).parents[2] / "config" / "settings.yaml"
    settings = yaml.safe_load(file.read_text())
    return boto3.Session(profile_name=settings["profile"], region_name=settings["region"])
