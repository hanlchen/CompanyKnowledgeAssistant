"""The only code that calls Amazon Bedrock."""

import json
from collections.abc import Callable, Mapping
from typing import Any

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from langchain_aws import ChatBedrockConverse

from rag.models.interface import ModelReply, ModelUnavailableError
from rag.models.spending import Allowance, Price

NOT_BILLED = {
    "AccessDeniedException",
    "ResourceNotFoundException",
    "ThrottlingException",
    "ValidationException",
}
TEMPLATE_TOKENS = 500
"""Room for the tokens a model's own prompt template adds."""


def bedrock_client(session: boto3.Session, timeout: float) -> Any:  # noqa: ANN401
    """One attempt only: a hidden retry could be billed without being counted."""
    config = Config(
        retries={"total_max_attempts": 1},
        read_timeout=timeout,
        connect_timeout=10,
        max_pool_connections=60,
    )
    return session.client("bedrock-runtime", config=config)


def most_tokens(text: str) -> int:
    """A token is at least one byte, so this is never too low."""
    return len(text.encode()) + TEMPLATE_TOKENS


def likely_tokens(text: str) -> int:
    """About twice the real number: our documents and prompts have at least 3.6 bytes a token.

    For the limit of a whole run. Each call still sets aside `most_tokens`, so a run can stop early
    but never pass its limit.
    """
    return len(text.encode()) // 2 + TEMPLATE_TOKENS


def _spend[T](
    allowance: Allowance,
    price: Price,
    most_input: int,
    most_output: int,
    call: Callable[[], tuple[T, int, int]],
) -> T:
    reserved = price.cost(most_input, most_output)
    allowance.reserve(reserved)
    # Until AWS says otherwise, assume the whole reservation was billed.
    actual, used_in, used_out = reserved, 0, 0
    try:
        result, used_in, used_out = call()
        actual = price.cost(used_in, used_out)
        return result
    except ClientError as error:
        code = error.response["Error"]["Code"]
        if code in NOT_BILLED:
            actual = type(reserved)(0)
        if code in NOT_BILLED - {"ThrottlingException"}:
            raise
        raise ModelUnavailableError(code) from error
    except BotoCoreError as error:
        raise ModelUnavailableError(type(error).__name__) from error
    finally:
        allowance.settle(reserved, actual, used_in, used_out)


class BedrockChatModel:
    def __init__(
        self,
        model: str,
        *,
        client: Any,  # noqa: ANN401
        price: Price,
        allowance: Allowance,
        extra: Mapping[str, Any] | None = None,
    ) -> None:
        self._price = price
        self._allowance = allowance
        self._chat = ChatBedrockConverse(
            model=model,
            client=client,
            bedrock_client=client,
            temperature=0,
            disable_streaming=True,
            additional_model_request_fields=dict(extra) if extra else None,
        )

    def complete(
        self, *, system: str, prompt: str, schema: Mapping[str, Any], max_output_tokens: int
    ) -> ModelReply:
        schema_text = json.dumps(schema)
        output_config = {
            "textFormat": {
                "type": "json_schema",
                "structure": {"jsonSchema": {"name": "reply", "schema": schema_text}},
            }
        }

        def call() -> tuple[ModelReply, int, int]:
            message = self._chat.invoke(
                [("system", system), ("human", prompt)],
                output_config=output_config,
                max_tokens=max_output_tokens,
            )
            usage = message.usage_metadata
            if usage is None:
                raise ModelUnavailableError("The reply has no token counts")
            used_in, used_out = usage["input_tokens"], usage["output_tokens"]
            return ModelReply(str(message.text), used_in, used_out), used_in, used_out

        most_input = most_tokens(system + prompt + schema_text)
        return _spend(self._allowance, self._price, most_input, max_output_tokens, call)


class TitanEmbedder:
    """Uses boto3 because LangChain doesn't return the token count, which the ledger needs."""

    def __init__(
        self,
        model: str,
        *,
        client: Any,  # noqa: ANN401
        price: Price,
        allowance: Allowance,
    ) -> None:
        self._model = model
        self._client = client
        self._price = price
        self._allowance = allowance

    def embed(self, text: str) -> list[float]:
        body = json.dumps({"inputText": text, "dimensions": 1024, "normalize": True})

        def call() -> tuple[list[float], int, int]:
            response = self._client.invoke_model(modelId=self._model, body=body)
            reply = json.loads(response["body"].read())
            return reply["embedding"], reply["inputTextTokenCount"], 0

        return _spend(self._allowance, self._price, most_tokens(text), 0, call)
