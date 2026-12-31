import pytest

from app.content_intelligence.facts import extract_facts
from app.question_intelligence.open_questions import generate_open_questions, make_open_question

FACT = "The highest life expectancy was 82,4 years in Switzerland."


def reply(question, answer):
    return lambda prompt: f'{{"question": "{question}", "answer": "{answer}"}}'


def test_drops_citations_and_short_lines():
    text = "Title\n• " + FACT + " (Glick M. J Dent. 2017;57:1-3.)"

    assert extract_facts(text) == [FACT]


def test_keeps_answer_taken_from_the_sentence():
    question = make_open_question(FACT, 1, model=reply("Which country ranked first?", "Switzerland"))

    assert question.evidence == FACT


def test_rejects_answer_not_in_the_sentence():
    with pytest.raises(ValueError):
        make_open_question(FACT, 1, model=reply("Which country ranked first?", "Norway"))
        



def test_rejects_empty_answer():
    with pytest.raises(ValueError, match="no answer"):
        make_open_question(FACT, 1, model=reply("Which country ranked first?", ""))
        
        


def test_skips_heading_questions():
    text = "Why is this heading long enough to be kept here? " + FACT
    model = reply("Which country ranked first?", "Switzerland")

    accepted, rejected = generate_open_questions(text, 1, model=model)

    assert len(accepted) == 1
    assert rejected == []