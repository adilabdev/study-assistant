import json

from app.question_intelligence.generator import generate_questions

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