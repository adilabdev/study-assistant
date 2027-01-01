import time

import pymupdf
import pytest
from fastapi.testclient import TestClient

from app import database
from app.question_intelligence.course_map import build_course_map
from app.question_intelligence.page_questions import drop_overlaps, generate_page_questions, split_page
from app.schemas import Question
from app.web import main

PAGE = "A stack is a last in first out structure. Push adds an element to the top of the stack."

REPLY = """TOPIC: How a stack works
Q: What is a stack?
- a last in first out structure
Q: What does push do?
- Push adds one element to the top of the stack
Q: What does pop do?
- Pop removes the oldest element from the queue
"""


def fake_model(prompt, *args, **kwargs):
    return REPLY if "TOPIC:" in prompt else "p. 1-1: stacks"


def test_page_questions_checks_answers_against_the_page():
    topics = []
    accepted, rejected = generate_page_questions(PAGE, 1, model=fake_model, topics=topics)
    assert [q.text for q in accepted] == ["What is a stack?", "What does push do?"]
    assert accepted[1].answer.endswith("(~)")
    assert any("pop" in reason for reason in rejected)
    assert topics == [(1, "How a stack works")]


def test_split_page_loses_no_text():
    text = "A line that ends here.\n" * 200
    pieces = split_page(text)
    assert len(pieces) > 1
    assert "".join(pieces) == text


def test_drop_overlaps_keeps_the_longer_answer():
    long = "alpha bravo charlie delta echo foxtrot golf hotel india juliet"
    questions = [Question("short", long.rsplit(" ", 2)[0], 1, "e"), Question("long", long, 1, "e")]
    assert [q.text for q in drop_overlaps(questions)] == ["long"]


def test_course_map_contains_overview_and_sections():
    result = build_course_map([(1, "stacks")], [PAGE * 3], model=lambda prompt: "p. 1-1: stacks")
    assert "--- p. 1-1 ---" in result


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(main, "UPLOAD_DIR", tmp_path / "uploads")
    monkeypatch.setenv("MODEL_PROVIDER", "local")
    monkeypatch.setattr("app.ai_engine.local.generate_local", fake_model)
    return TestClient(main.app)


def test_upload_edit_and_delete(client):
    document = pymupdf.open()
    document.new_page().insert_textbox((50, 50, 500, 700), "\n".join([PAGE.replace(". ", ".\n")] * 3))
    job_id = client.post("/jobs", files={"file": ("notes.pdf", document.tobytes())}).json()["id"]
    for _ in range(100):
        job = client.get(f"/jobs/{job_id}").json()
        if job["status"] != "running":
            break
        time.sleep(0.1)
    assert job["status"] == "done"
    assert job["questions"] and job["summary"]

    question_id = job["questions"][0]["id"]
    assert client.put(f"/questions/{question_id}", json={"text": "New?", "answer": "Yes"}).status_code == 200
    assert client.put(f"/questions/{question_id}", json={"text": " ", "answer": "Yes"}).status_code == 400
    assert client.get(f"/jobs/{job_id}").json()["questions"][0]["text"] == "New?"

    assert client.delete(f"/jobs/{job_id}").status_code == 200
    assert client.get(f"/jobs/{job_id}").status_code == 404


def test_only_pdf_files_are_accepted(client):
    assert client.post("/jobs", files={"file": ("a.pdf", b"not a pdf")}).status_code == 400
    


def test_page_and_scripts_are_served(client):
    page = client.get("/").text
    for name in ["style.css", "app.js", "cards.js", "study.js", "export.js"]:
        assert f"/static/{name}" in page
        assert client.get(f"/static/{name}").status_code == 200