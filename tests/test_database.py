from app import database
from app.schemas import Question


def test_saves_and_deletes_questions(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    database.create_job("a", "notes.pdf")
    database.add_question("a", Question("Q?", "A", 1, "evidence"))
    database.update_job("a", "done", 1, 1)

    job = database.get_job("a")
    assert job["status"] == "done"
    assert job["questions"][0]["text"] == "Q?"

    database.delete_question(job["questions"][0]["id"])
    assert database.get_job("a")["questions"] == []
    assert database.get_job("missing") is None