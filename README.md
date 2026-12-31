# Study Assistant

Turns lecture-note PDFs into study questions using a local language model.

**Status:** early development. Generated questions need human review.

## What works now

- Extract text, page images and highlight annotations from PDFs
- Parse numbered multiple-choice questions from an exam file
- Generate questions with a local model through Ollama
- Reject questions whose evidence or answer is not found in the source text

## Not yet supported

- OCR for scanned pages and handwriting
- Web interface

## Setup

Requires Python 3.12 and [Ollama](https://ollama.com).

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
ollama pull gemma3:4b
```

Create a `.env` file:

```text
MODEL_PROVIDER=local
LOCAL_MODEL=gemma3:4b
```

## Usage

```powershell
# Multiple-choice questions from page 3
python -m app.question_intelligence.generator data/notes.pdf 3 Turkish

# Open questions from page 3
python -m app.question_intelligence.open_questions data/notes.pdf 3 Turkish

# Parse an existing exam file
python -m app.question_intelligence.parser data/exams/exam.pdf

# Tests
python -m pytest
```

Put your own PDFs in `data/`. That folder is not tracked by Git.