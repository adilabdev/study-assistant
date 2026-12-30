import pytest

from app.schemas import Question


def test_accepts_open_question():
    question = Question(text="What is X?", answer="Y", page=1, evidence="X is Y.")

    assert question.options == []


def test_rejects_missing_evidence():
    with pytest.raises(ValueError):
        Question(text="What is X?", answer="Y", page=1, evidence="  ")


def test_rejects_answer_outside_options():
    with pytest.raises(ValueError):
        Question(text="What is X?", answer="Y", page=1, evidence="X is Y.", options=["A", "B"])