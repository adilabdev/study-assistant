# Study Assistant

Upload lecture notes as a PDF and get study questions, answers and a short summary.
Runs locally and for free with [Ollama](https://ollama.com). Notes stay on your computer.

## Goals

- Create study questions from any lecture PDF, in the language of the notes.
- Ask what matters for learning the topic, readable without having seen the PDF.
- Keep answers tied to the source page.
- Learn from past exam questions and the instructor's style (planned).

## How it works

```mermaid
flowchart TD
    A["PDF upload"] --> B["Read text and tables (PyMuPDF)"]
    B --> C{"What is on the page?"}
    C -->|"table"| D["Questions built by rules, no model"]
    C -->|"text"| E["Split dense pages, ask the local model"]
    C -->|"code without T(n) table, or picture"| F["No questions yet"]
    E --> G["Check answers against the page"]
    D --> H["Drop overlapping questions"]
    G --> H
    H --> I[("SQLite")]
    E --> J["Page topics"]
    J --> K["Summary by sections"]
    K --> I
    I --> L["Web page: study, edit, export"]
```

Answers marked `(~)` are close to the page text but not word for word. Check them.

## Features

- Web page with upload, progress bars and timings
- Questions from text and tables, each with its page image
- Edit or delete questions, delete a whole PDF
- Study mode with "I knew it" / "Again"
- Export to Anki or Markdown
- "Ask Google" and "Ask ChatGPT" buttons (these send the question outside your computer)

## Setup

Requires Python 3.12 and Ollama.

```powershell
git clone https://github.com/adilabdev/study-assistant.git
cd study-assistant
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
ollama pull qwen3.5:4b
```

Create a `.env` file:

```
MODEL_PROVIDER=local
LOCAL_MODEL=qwen3.5:4b
```

For the online option set `MODEL_PROVIDER=online`, `GEMINI_MODEL` and `GEMINI_API_KEY`.
Your text is then sent to Google.

## Run

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.web.main:app
```

Open http://127.0.0.1:8000 and type the language, for example `Turkish`. Stop with `Ctrl+C`.

Other commands:

```powershell
python -m pytest
python -m app.question_intelligence.page_questions data\inbox\notes.pdf 6 Turkish
ollama ps
```

## Project layout

```mermaid
flowchart LR
    web["app/web<br/>API and page"] --> doc["app/document_intelligence<br/>read PDF, tables"]
    web --> q["app/question_intelligence<br/>questions and summary"]
    web --> db["app/database.py<br/>SQLite"]
    q --> ai["app/ai_engine<br/>local or online model"]
```

## What we learned

| Problem | Change |
|---|---|
| Sentence by sentence generation missed lists | Send the whole page |
| Model returned broken JSON | Simple `Q:` and `-` line format |
| Table questions were poor | Build them with rules |
| Good answers rejected for small rewording | Accept near matches, mark `(~)` |
| Topics skipped on dense pages | Split pages into smaller pieces |
| Smaller model was faster but unreadable in Turkish | Stay with `qwen3.5:4b` |

## Known limitations

- Slow on small GPUs: about 18 minutes for a 10 page document on a GTX 1050 Ti.
- No OCR. Scanned pages and pictures are not read.
- Starred or highlighted parts are not yet used by the web page.
- The summary and some answers can be wrong.
- `app.cli` still uses the older sentence method.

## Roadmap

```mermaid
flowchart LR
    A["Done: questions, summary, web, study"] --> B["Next: measure quality"]
    B --> C["Better coverage and accuracy"]
    C --> D["Past exam questions"]
    D --> E["OCR, pictures, speed"]
```

- [ ] Coverage check against a list of must-know topics
- [ ] Two step generation: find key points, then ask
- [ ] Questions about code
- [ ] Use past exam questions as style examples
- [ ] Save study progress and spaced repetition
- [ ] Reuse results when the same PDF is uploaded again
- [ ] OCR and picture pages