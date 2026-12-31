import threading
import uuid
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from app.cli import MIN_PAGE_LENGTH
from app.document_intelligence.reader import read_pages
from app.question_intelligence.generator import SAME_LANGUAGE
from app.question_intelligence.page_questions import generate_page_questions

UPLOAD_DIR = Path("data/uploads")
INDEX_PAGE = Path(__file__).parent / "index.html"

app = FastAPI(title="Study Assistant")
jobs: dict[str, dict] = {}


def run_job(job: dict, pdf_path: Path, language: str) -> None:
    try:
        pages = read_pages(pdf_path)
        job["total"] = len(pages)
        for page_number, page_text in enumerate(pages, start=1):
            if len(page_text.strip()) >= MIN_PAGE_LENGTH:
                try:
                    accepted, rejected = generate_page_questions(page_text, page_number, language=language)
                    job["questions"].extend(asdict(question) for question in accepted)
                    job["rejected"] += len(rejected)
                except OSError as error:
                    job["warnings"].append(f"page {page_number}: {error}")
            job["page"] = page_number
        job["status"] = "done"
    except Exception as error:
        job["status"] = "failed"
        job["warnings"].append(str(error))


@app.get("/")
def index() -> FileResponse:
    return FileResponse(INDEX_PAGE)


@app.post("/jobs")
def create_job(file: UploadFile, language: str = Form("")) -> dict:
    content = file.file.read()
    if not content.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")
    job_id = uuid.uuid4().hex
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    pdf_path = UPLOAD_DIR / f"{job_id}.pdf"
    pdf_path.write_bytes(content)
    jobs[job_id] = {"status": "running", "page": 0, "total": 0, "rejected": 0, "questions": [], "warnings": []}
    threading.Thread(target=run_job, args=(jobs[job_id], pdf_path, language or SAME_LANGUAGE),
                     daemon=True).start()
    return {"id": job_id}


@app.get("/jobs/{job_id}")
def get_job(job_id: str) -> dict:
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return jobs[job_id]