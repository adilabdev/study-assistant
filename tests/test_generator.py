import json

import pytest

from app.question_intelligence.generator import check_answer, generate_questions

PAGE = "The mitochondria produces most of the\nenergy used by the cell."


def fake_model(evidence):
    item = {
        "question": "Which organelle produces most energy?",
        "options": ["Nucleus", "Mitochondria", "Ribosome", "Golgi", "Lysosome"],
        "answer": "B",
        "evidence": evidence,
    }
    return lambda prompt: "```json\n" + json.dumps([item]) + "\n```"


def test_accepts_question_with_real_evidence():
    model = fake_model("The mitochondria produces most of the energy used by the cell.")

    accepted, rejected = generate_questions(PAGE, 1, model=model)

    assert accepted[0].answer == "Mitochondria"
    assert rejected == []


def test_rejects_invented_evidence():
    model = fake_model("The nucleus produces all of the energy in the cell.")

    accepted, rejected = generate_questions(PAGE, 1, model=model)

    assert accepted == []
    assert len(rejected) == 1
    


def test_prompt_names_the_language():
    prompts = []

    def model(prompt):
        prompts.append(prompt)
        return "[]"

    generate_questions(PAGE, 1, model=model, language="Turkish")

    assert "option in Turkish" in prompts[0]
    



def test_rejects_number_missing_from_evidence():
    with pytest.raises(ValueError):
        check_answer("52,2", ["52,2", "75,6"], "Lesotho 52,5 and Chad 53,7")


def test_rejects_second_option_found_in_evidence():
    with pytest.raises(ValueError):
        check_answer("Caries", ["Caries", "Periodontitis"], "caries and periodontitis are common")


def test_allows_other_numbers_from_the_same_sentence():
    check_answer("75,6", ["70,8", "73,2", "75,6"], "world 73,2 men 70,8 women 75,6")