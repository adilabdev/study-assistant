import threading
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

import pymupdf
from fastapi import FastAPI, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response

from app import database
from app.cli import MIN_PAGE_LENGTH
from app.document_intelligence.tables import read_pages_with_tables
from app.question_intelligence.generator import SAME_LANGUAGE
from app.question_intelligence.page_questions import generate_page_questions, words
from app.question_intelligence.table_questions import generate_table_questions

UPLOAD_DIR = Path("data/uploads")
INDEX_PAGE = Path(__file__).parent / "index.html"


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.mark_interrupted()
    yield


app = FastAPI(title="Study Assistant", lifespan=lifespan)


def run_job(job_id: str, pdf_path: Path, language: str) -> None:
    page_number, total, errors = 0, 0, 0
    seen = set()
    try:
        pages = read_pages_with_tables(pdf_path)
        total = len(pages)
        database.update_job(job_id, "running", 0, total)
        for page_number, page_text in enumerate(pages, start=1):
            if len(page_text.strip()) >= MIN_PAGE_LENGTH:
                try:
                    accepted = generate_table_questions(pdf_path, page_number)
                    if not accepted:
                        accepted, _ = generate_page_questions(page_text, page_number, language=language)
                    for question in accepted:
                        key = (words(question.text), words(question.answer))
                        if key in seen:
                            continue
                        seen.add(key)
                        database.add_question(job_id, question)
                except OSError as error:
                    errors += 1
                    print(f"page {page_number}: {error}")
            database.update_job(job_id, "running", page_number, total)
        status = f"done, {errors} pages failed" if errors else "done"
    except Exception as error:
        status = "failed"
        print(error)
    database.update_job(job_id, status, page_number, total)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(INDEX_PAGE)


@app.get("/jobs")
def jobs() -> list[dict]:
    return database.list_jobs()


@app.post("/jobs")
def create_job(file: UploadFile, language: str = Form("")) -> dict:
    content = file.file.read()
    if not content.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")
    job_id = uuid.uuid4().hex
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    pdf_path = UPLOAD_DIR / f"{job_id}.pdf"
    pdf_path.write_bytes(content)
    database.create_job(job_id, file.filename or "document.pdf")
    threading.Thread(target=run_job, args=(job_id, pdf_path, language or SAME_LANGUAGE),
                     daemon=True).start()
    return {"id": job_id}


@app.get("/jobs/{job_id}")
def get_job(job_id: str) -> dict:
    job = database.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.delete("/questions/{question_id}")
def delete_question(question_id: int) -> dict:
    database.delete_question(question_id)
    return {"deleted": question_id}



@app.get("/jobs/{job_id}/pages/{page_number}")
def get_page_image(job_id: str, page_number: int) -> Response:
    if database.get_job(job_id) is None:
        raise HTTPException(status_code=404, detail="Job not found")
    with pymupdf.open(UPLOAD_DIR / f"{job_id}.pdf") as document:
        if not 1 <= page_number <= len(document):
            raise HTTPException(status_code=404, detail="Page not found")
        image = document[page_number - 1].get_pixmap(dpi=100).tobytes("png")
    return Response(content=image, media_type="image/png")