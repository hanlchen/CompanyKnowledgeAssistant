import pytest

from rag.evals.search_metrics import average, first_place, recall, reciprocal_rank, to_documents


def test_chunks_become_documents_in_order_of_their_best_chunk() -> None:
    assert to_documents(["b#0002", "a#0001", "b#0001", "c#0009"]) == ["b", "a", "c"]


def test_by_hand() -> None:
    found = ["x", "a", "y", "b"]
    assert recall(found, ["a", "b", "c", "d"]) == 0.5
    assert reciprocal_rank(found, ["b", "a"]) == 0.5
    assert reciprocal_rank(found, ["c"]) == 0
    late = [*"0123456789", "a"]
    assert recall(late, ["a"]) == 0
    assert reciprocal_rank(late, ["a"]) == 0


def test_average_skips_questions_without_a_document() -> None:
    score = average([(["a"], ["a"]), (["x", "b"], ["b", "c"]), (["x"], [])])
    assert score.questions == 2
    assert score.recall == pytest.approx(0.75)
    assert score.mrr == pytest.approx(0.75)
    assert average([]).questions == 0


def test_places() -> None:
    assert first_place(["x", "b", "a"], ["a", "b"]) == 2
    assert first_place(["x"], ["a"]) is None
    late = [*"0123456789", "a"]
    score = average([(["a"], ["a"]), (["x", "y", "a"], ["a"]), (late, ["a"]), (["x"], ["a"])])
    assert (score.top_1, score.top_3, score.top_5, score.top_10) == (0.25, 0.5, 0.5, 0.5)
