import io
import json
from decimal import Decimal
from typing import Any

import boto3
import pytest
from botocore.exceptions import ClientError, ReadTimeoutError

from rag.models.bedrock import BedrockChatModel, TitanEmbedder, bedrock_client
from rag.models.interface import ModelReply, ModelUnavailableError
from rag.models.spending import Allowance, Price, SpendingError
from rag.models.warmup import NOT_APPROVED, estimate, warm_up

PRICE = Price(Decimal("0.15"), Decimal("0.65"))
SCHEMA = {"type": "object", "properties": {}, "additionalProperties": False}
MODELS = {"answer": "nvidia.a", "judge": "deepseek.v3.2", "embedding": "amazon.e"}
PRICES = dict.fromkeys([*MODELS.values(), NOT_APPROVED], PRICE)


def refused(code: str) -> ClientError:
    return ClientError({"Error": {"Code": code, "Message": ""}}, "Converse")


class FakeBedrock:
    """Stands in for the boto3 client, one level below LangChain."""

    def __init__(self, *replies: str | Exception) -> None:
        self._replies = list(replies)
        self.requests: list[dict[str, Any]] = []

    def converse(self, **request: Any) -> dict[str, Any]:  # noqa: ANN401
        self.requests.append(request)
        reply = self._replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return {
            "output": {"message": {"role": "assistant", "content": [{"text": reply}]}},
            "stopReason": "end_turn",
            "usage": {"inputTokens": 1000, "outputTokens": 100, "totalTokens": 1100},
            "metrics": {"latencyMs": 1},
            "ResponseMetadata": {},
        }

    def invoke_model(self, *, modelId: str, body: str) -> dict[str, Any]:  # noqa: N803
        self.requests.append({"modelId": modelId, **json.loads(body)})
        reply = {"embedding": [0.0] * 1024, "inputTextTokenCount": 10}
        return {"body": io.BytesIO(json.dumps(reply).encode())}


def ask(client: FakeBedrock, allowance: Allowance, **extra: str) -> ModelReply:
    model = BedrockChatModel(
        "nvidia.a", client=client, price=PRICE, allowance=allowance, extra=extra
    )
    return model.complete(system="s", prompt="p", schema=SCHEMA, max_output_tokens=300)


def test_what_is_sent_and_counted() -> None:
    client, allowance = FakeBedrock("{}"), Allowance(Decimal(1))
    assert ask(client, allowance, reasoning_effort="none") == ModelReply("{}", 1000, 100)
    request = client.requests[0]
    assert request["modelId"] == "nvidia.a"
    assert request["inferenceConfig"] == {"maxTokens": 300, "temperature": 0}
    assert request["additionalModelRequestFields"] == {"reasoning_effort": "none"}
    sent = request["outputConfig"]["textFormat"]["structure"]["jsonSchema"]["schema"]
    assert json.loads(sent) == SCHEMA
    assert allowance.spent == Decimal("0.000215")
    assert (allowance.input_tokens, allowance.output_tokens) == (1000, 100)


def test_no_call_without_enough_allowance() -> None:
    client = FakeBedrock("{}")
    with pytest.raises(SpendingError):
        ask(client, Allowance(Decimal("0.0001")))
    assert not client.requests


@pytest.mark.parametrize(
    ("error", "raised", "billed"),
    [
        (ReadTimeoutError(endpoint_url="x"), ModelUnavailableError, True),
        (refused("ModelTimeoutException"), ModelUnavailableError, True),
        (refused("InternalServerException"), ModelUnavailableError, True),
        (refused("ThrottlingException"), ModelUnavailableError, False),
        (refused("AccessDeniedException"), ClientError, False),
        (refused("ValidationException"), ClientError, False),
    ],
)
def test_a_call_that_may_be_billed_stays_counted(
    error: Exception, raised: type[Exception], billed: bool
) -> None:
    client, allowance = FakeBedrock(error), Allowance(Decimal(1))
    with pytest.raises(raised):
        ask(client, allowance)
    assert len(client.requests) == 1
    assert (allowance.spent > PRICE.cost(0, 300)) is billed
    if not billed:
        assert allowance.spent == 0


def test_no_hidden_retries() -> None:
    session = boto3.Session("test", "test", region_name="us-east-2")
    config = bedrock_client(session, timeout=20).meta.config
    assert config.retries["total_max_attempts"] == 1
    assert config.read_timeout == 20


def test_embedding() -> None:
    client, allowance = FakeBedrock(), Allowance(Decimal(1))
    embedder = TitanEmbedder("amazon.e", client=client, price=PRICE, allowance=allowance)
    assert len(embedder.embed("hello")) == 1024
    assert client.requests[0]["dimensions"] == 1024
    assert allowance.input_tokens == 10


GOOD = (
    '{"answerable": true, "claims": [{"text": "t", "chunk_ids": ["c1"], "conflict": false}]}',
    '{"answerable": false, "claims": []}',
    '{"correct": true}',
    '{"correct": false}',
)


@pytest.mark.parametrize(
    ("replies", "blocked", "passed"),
    [
        (GOOD, refused("AccessDeniedException"), True),
        (GOOD, "{}", False),
        ((*GOOD[:3], GOOD[2]), refused("AccessDeniedException"), False),
        ((*GOOD[:2], GOOD[3], GOOD[3]), refused("AccessDeniedException"), False),
        (("not json", *GOOD[1:]), refused("AccessDeniedException"), False),
        ((GOOD[1], *GOOD[1:]), refused("AccessDeniedException"), False),
        ((refused("ThrottlingException"), *GOOD[1:]), refused("AccessDeniedException"), False),
        ((refused("AccessDeniedException"), *GOOD[1:]), refused("AccessDeniedException"), False),
    ],
)
def test_warmup(replies: tuple[Any, ...], blocked: str | Exception, passed: bool) -> None:
    lines: list[str] = []
    limit = estimate(MODELS, PRICES, 1)
    client = FakeBedrock(*replies[:2], '{"best": [2, 1]}', *replies[2:], blocked)
    assert warm_up(client, MODELS, PRICES, Allowance(limit), 1, lines.append) is passed
    assert len([line for line in lines if not line.startswith("  ")]) == 7
    assert any("not json" in line for line in lines) is ("not json" in replies)
