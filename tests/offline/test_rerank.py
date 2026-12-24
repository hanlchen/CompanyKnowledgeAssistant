import hashlib
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from rag.search import rerank as module
from rag.search.interface import Chunk, SearchHit
from rag.search.rerank import CrossEncoder, download, keep, rerank


def hit(key: str, text: str = "") -> SearchHit:
    chunk = Chunk(key, key.partition("#")[0], "t", text, "jira", "eng", ("company",))
    return SearchHit(chunk, 0.0)


class ByLength:
    def scores(self, question: str, texts: Sequence[str]) -> list[float]:  # noqa: ARG002
        return [float(len(text)) for text in texts]


def test_best_first_and_nothing_lost() -> None:
    hits = [hit("a#1", "x"), hit("b#1", "xxx"), hit("c#1", "xx")]
    assert [h.chunk.key for h in rerank(ByLength(), "q", hits)] == ["b#1", "c#1", "a#1"]
    assert rerank(ByLength(), "q", []) == []


def test_keep_at_most_two_from_a_document() -> None:
    hits = [hit(key) for key in ("a#1", "a#2", "a#3", "b#1", "c#1")]
    assert [h.chunk.key for h in keep(hits, 4)] == ["a#1", "a#2", "b#1", "c#1"]
    assert [h.chunk.key for h in keep(hits, 1)] == ["a#1"]


def test_a_changed_model_file_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    class Reply:
        def __enter__(self) -> "Reply":
            return self

        def __exit__(self, *_: object) -> None: ...

        def read(self) -> bytes:
            return b"model"

    asked: list[str] = []

    def fake(url: str, **_: Any) -> Reply:  # noqa: ANN401
        asked.append(url)
        return Reply()

    monkeypatch.setattr(module, "urlopen", fake)
    good = hashlib.sha256(b"model").hexdigest()
    settings = {"model": "m", "revision": "r", "files": {"onnx/a.onnx": good}}
    download(settings, tmp_path)
    download(settings, tmp_path)
    assert len(asked) == 1
    with pytest.raises(ValueError, match="checksum"):
        download(settings | {"files": {"b.json": "0"}}, tmp_path)
    assert not (tmp_path / "b.json").exists()
    assert (tmp_path / "onnx/a.onnx").exists()


@pytest.mark.skipif(not Path("data/reranker/2_Dense").exists(), reason="Needs the downloaded model")
def test_the_real_model() -> None:
    model, question = CrossEncoder(Path("data/reranker")), "How long are audit logs kept?"
    texts = ["The cafe opens at nine.", "word " * 3000, "Audit logs are kept for 90 days."]
    scores = model.scores(question, texts)
    assert max(scores) == scores[2]
    # The score of a text doesn't depend on the others in its batch.
    assert model.scores(question, texts[2:])[0] == pytest.approx(scores[2], abs=0.2)
    # The example in the model's description. This smaller version of the model is a little off.
    planets = [
        "Venus is often called Earth's twin because of its similar size and proximity.",
        "Mars, known for its reddish appearance, is often referred to as the Red Planet.",
        "Jupiter, the largest planet in our solar system, has a prominent red spot.",
        "Saturn, famous for its rings, is sometimes mistaken for the Red Planet.",
    ]
    scores = model.scores("Which planet is known as the Red Planet?", planets)
    assert scores == pytest.approx([6.22, 10.81, 8.56, 9.88], abs=0.5)
