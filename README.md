# Study Assistant

Generates study questions from lecture-note PDFs using a local language model.

## Features
- Upload a PDF in the browser and watch questions appear page by page
- Questions with short or list answers, checked against the page text
- Delete weak questions and download the rest as Markdown
- Runs locally with Ollama, no paid API

## Setup (Windows PowerShell)
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
ollama pull qwen3.5:4b
```

Create a `.env` file:
```
MODEL_PROVIDER=local
LOCAL_MODEL=qwen3.5:4b
```

## Usage
```powershell
python -m uvicorn app.web.main:app
```
Open http://127.0.0.1:8000

## Tests
```powershell
python -m pytest
```

## Limitations
- Text-based PDFs only (no OCR yet)
- Tables and diagrams are not understood
- Questions need human review
- Results are lost when the page is reloaded or the server restarts