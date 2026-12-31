from app.schemas import Question
from eval.run import evaluate


def test_collects_results_from_each_page():
    def make_questions(text, number, language):
        question = Question("Q?", "A", number, text)
        return [question], ["bad one"]

    report = evaluate(["first", "second"], [1, 2], "English", make_questions=make_questions)

    assert report["rejected"] == 2
    assert [item["page"] for item in report["questions"]] == [1, 2]
    assert report["questions"][0]["usable"] is None