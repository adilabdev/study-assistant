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
    


def test_question_without_space_after_number():
    first, second = parse_questions("9. Nine?\n A) x\n B) y\n10.Ten?\n A) x\n B) y\n")

    assert second.number == 10
    assert first.options == ["x", "y"]



def test_uses_number_order_to_find_questions():
    text = "25. Which?\n A) x\n26.45 year old patient?\n A) y\n2.5 mm deep\n B) z\n"

    first, second = parse_questions(text)

    assert second.number == 26
    assert second.text == "45 year old patient?"
    assert second.options == ["y 2.5 mm deep", "z"]