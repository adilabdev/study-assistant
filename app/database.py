import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path("data/study.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'running',
    page INTEGER NOT NULL DEFAULT 0,
    total INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY,
    job_id TEXT NOT NULL REFERENCES jobs(id),
    text TEXT NOT NULL,
    answer TEXT NOT NULL,
    page INTEGER NOT NULL,
    evidence TEXT NOT NULL
);
"""


def run(sql: str, values: tuple = (), path: Path | None = None) -> list[dict]:
    path = path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as connection:
        connection.row_factory = sqlite3.Row
        connection.executescript(SCHEMA)
        with connection:
            rows = connection.execute(sql, values).fetchall()
    return [dict(row) for row in rows]


def create_job(job_id: str, filename: str) -> None:
    run("INSERT INTO jobs (id, filename) VALUES (?, ?)", (job_id, filename))


def update_job(job_id: str, status: str, page: int, total: int) -> None:
    run("UPDATE jobs SET status = ?, page = ?, total = ? WHERE id = ?", (status, page, total, job_id))


def add_question(job_id: str, question) -> None:
    run("INSERT INTO questions (job_id, text, answer, page, evidence) VALUES (?, ?, ?, ?, ?)",
        (job_id, question.text, question.answer, question.page, question.evidence))


def delete_question(question_id: int) -> None:
    run("DELETE FROM questions WHERE id = ?", (question_id,))


def get_job(job_id: str) -> dict | None:
    jobs = run("SELECT * FROM jobs WHERE id = ?", (job_id,))
    if not jobs:
        return None
    questions = run("SELECT * FROM questions WHERE job_id = ? ORDER BY id", (job_id,))
    return {**jobs[0], "questions": questions}



def list_jobs() -> list[dict]:
    return run("SELECT id, filename, status FROM jobs ORDER BY rowid DESC")


def mark_interrupted() -> None:
    run("UPDATE jobs SET status = 'interrupted' WHERE status = 'running'")
    



SCHEMA += """
CREATE TABLE IF NOT EXISTS summaries (
    job_id TEXT PRIMARY KEY REFERENCES jobs(id),
    text TEXT NOT NULL
);
"""


def save_summary(job_id: str, text: str) -> None:
    run("INSERT OR REPLACE INTO summaries (job_id, text) VALUES (?, ?)", (job_id, text))


def get_summary(job_id: str) -> str:
    rows = run("SELECT text FROM summaries WHERE job_id = ?", (job_id,))
    return rows[0]["text"] if rows else ""



def delete_job(job_id: str) -> None:
    run("DELETE FROM questions WHERE job_id = ?", (job_id,))
    run("DELETE FROM summaries WHERE job_id = ?", (job_id,))
    run("DELETE FROM jobs WHERE id = ?", (job_id,))
    


def update_question(question_id: int, text: str, answer: str) -> None:
    run("UPDATE questions SET text = ?, answer = ? WHERE id = ?", (text, answer, question_id))