import pytest
from pydantic import ValidationError

from rag.search.interface import Chunk, SearchHit
from rag.search.pick import CANDIDATES, PICKS, candidates, chosen, prompt


def hit(key: str) -> SearchHit:
    doc_id = key.partition("#")[0]
    return SearchHit(Chunk(key, doc_id, "t", f"text {key}", "jira", "eng", ("company",)), 0.0)


def test_each_document_is_listed_once_by_its_best_chunk() -> None:
    found = candidates([hit("a#1"), hit("a#0"), hit("b#0")], [hit("b#2"), hit("c#0")])
    assert [chunk.key for chunk in found] == ["b#0", "a#1", "c#0"]


def test_the_list_is_limited() -> None:
    assert len(candidates([hit(f"{n}#0") for n in range(90)], [])) == CANDIDATES


def test_picks_become_documents() -> None:
    chunks = [hit(f"d{n}#0").chunk for n in range(1, 21)]
    assert chosen('{"best": [3, 1, 3, 99]}', chunks) == ["d3", "d1"]
    assert len(chosen(f'{{"best": {list(range(1, 21))}}}', chunks)) == PICKS
    for bad in ('{"best": [0]}', '{"best": [1'):
        with pytest.raises(ValidationError):
            chosen(bad, chunks)


def test_passages_can_be_cut() -> None:
    text = prompt("Why?", [hit("a#0").chunk, hit("b#0").chunk], 4)
    assert text == "[1] text\n\n[2] text\n\nQuestion: Why?"
