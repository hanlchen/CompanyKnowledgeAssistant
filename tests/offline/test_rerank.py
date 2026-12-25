import logging
from decimal import Decimal

import pytest
from fakes import ScriptedModel

from rag.models.interface import ModelUnavailableError
from rag.models.spending import Price
from rag.search.interface import Chunk, SearchHit
from rag.search.rerank import PICKS, most_cost, rerank


def hit(key: str) -> SearchHit:
    doc_id = key.partition("#")[0]
    return SearchHit(Chunk(key, doc_id, "t", f"text {key}", "jira", "eng", ("company",)), 0.0)


HITS = [hit(key) for key in ("a#1", "b#1", "c#1", "a#2", "c#2")]


def keys(hits: list[SearchHit]) -> list[str]:
    return [hit.chunk.key for hit in hits]


def test_picks_come_first_and_nothing_is_lost() -> None:
    model = ScriptedModel(['{"best": [3, 3, 99, 1]}'])
    assert keys(rerank(model, "Why?", HITS)) == ["c#1", "a#1", "b#1", "c#2", "a#2"]
    # One passage for each document.
    assert model.prompts == ["[1] text a#1\n\n[2] text b#1\n\n[3] text c#1\n\nQuestion: Why?"]


def test_only_so_many_picks_count() -> None:
    hits = [hit(f"{n}#1") for n in range(1, 21)]
    order = keys(rerank(ScriptedModel([f'{{"best": {list(range(20, 0, -1))}}}']), "Why?", hits))
    assert order[: PICKS + 1] == [*(f"{n}#1" for n in range(20, 10, -1)), "1#1"]
    assert sorted(order) == sorted(keys(hits))


@pytest.mark.parametrize(
    "reply", [ModelUnavailableError("ReadTimeoutError"), '{"best": [0]}', '{"best": [3', "", "{}"]
)
def test_a_failure_keeps_the_search_order(
    reply: str | Exception, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.WARNING):
        assert rerank(ScriptedModel([reply]), "Secret question?", HITS) == HITS
    assert len(caplog.records) == 1
    assert "Secret" not in caplog.text and "text a" not in caplog.text


def test_nothing_to_reorder_means_no_call() -> None:
    assert rerank(ScriptedModel([]), "Why?", []) == []
    assert keys(rerank(ScriptedModel([]), "Why?", [hit("a#1"), hit("a#2")])) == ["a#1", "a#2"]


def test_cost_grows_with_the_passages() -> None:
    price = Price(Decimal("0.15"), Decimal("0.65"))
    assert 0 < most_cost("Why?", HITS[:1], price) < most_cost("Why?", HITS, price)
