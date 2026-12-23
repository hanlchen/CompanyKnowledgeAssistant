import pytest

from rag.data.questions import Question, mark, split

QUESTIONS: list[Question] = [
    {"question_id": f"{kind}-{n}", "question_type": kind, "expected_doc_ids": [f"d{n}"]}
    for kind, count in {"basic": 50, "semantic": 20}.items()
    for n in range(count)
]


def ids(questions: list[Question]) -> list[str]:
    return [q["question_id"] for q in questions]


def test_split() -> None:
    starter, development, test = split(
        QUESTIONS, starter={"basic": 3}, development_share=0.2, seed=1
    )
    assert (len(starter), len(development), len(test)) == (3, 14, 56)
    assert set(ids(starter)) <= set(ids(development))
    assert not set(ids(development)) & set(ids(test))
    assert set(ids(development + test)) == set(ids(QUESTIONS))
    assert sum(q["question_type"] == "semantic" for q in development) == 4


def test_split_does_not_depend_on_file_order() -> None:
    settings = {"starter": {"basic": 3}, "development_share": 0.2, "seed": 1}
    assert split(QUESTIONS, **settings) == split(QUESTIONS[::-1], **settings)


def test_too_many_starter_questions_is_an_error() -> None:
    with pytest.raises(ValueError):
        split(QUESTIONS, starter={"semantic": 5}, development_share=0.2, seed=1)


def test_mark() -> None:
    question: Question = {"expected_doc_ids": ["a", "b"]}
    assert mark(question, {"b"})["hidden_doc_ids"] == ["b"]
    assert not mark(question, {"b"})["scorable"]
    assert mark(question, {"c"})["scorable"]
