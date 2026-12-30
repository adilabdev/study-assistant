from app.question_intelligence.parser import parse_questions

SAMPLE = """1. First question?
 A) one
 B) two C) three
 D) four
 E) five
1 
2. Second question?
 A) red
 B) blue
"""


def test_splits_questions_and_options():
    first, second = parse_questions(SAMPLE)

    assert first.text == "First question?"
    assert first.options == ["one", "two", "three", "four", "five"]
    assert second.number == 2
    assert second.options == ["red", "blue"]