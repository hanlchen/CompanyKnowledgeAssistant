import json

import pytest
from fakes import HashEmbedder, ScriptedModel

from rag.models.interface import ModelReply, ModelUnavailableError


def ask(model: ScriptedModel) -> ModelReply:
    return model.complete(system="Be brief.", prompt="Hello there", schema={}, max_output_tokens=50)


def test_replies_come_in_order_including_broken_ones() -> None:
    model = ScriptedModel(['{"answerable": true}', "{not json", ModelUnavailableError("slow")])
    first = ask(model)
    assert json.loads(first.text) == {"answerable": True}
    assert (first.input_tokens, first.output_tokens) == (4, 2)
    with pytest.raises(json.JSONDecodeError):
        json.loads(ask(model).text)
    with pytest.raises(ModelUnavailableError):
        ask(model)


def test_an_unexpected_extra_call_fails() -> None:
    with pytest.raises(AssertionError, match="more often"):
        ask(ScriptedModel([]))


def test_embeddings_are_repeatable() -> None:
    assert HashEmbedder().embed("router restart") == HashEmbedder().embed("router restart")
    assert len(HashEmbedder().embed("")) == 256
