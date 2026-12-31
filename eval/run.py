import json
import os
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

from app.document_intelligence.reader import read_pages
from app.question_intelligence.generator import generate_questions


def evaluate(pages, page_numbers, language, make_questions=generate_questions) -> dict:
    questions = []
    rejected = 0
    for number in page_numbers:
        accepted, reasons = make_questions(pages[number - 1], number, language=language)
        questions += [asdict(question) | {"usable": None} for question in accepted]
        rejected += len(reasons)
        print(f"page {number}: accepted {len(accepted)}, rejected {len(reasons)}")
    return {"rejected": rejected, "questions": questions}


if __name__ == "__main__":
    load_dotenv()
    pdf_path, language = Path(sys.argv[1]), sys.argv[2]
    first, last = int(sys.argv[3]), int(sys.argv[4])
    model = os.environ["LOCAL_MODEL"]
    report = evaluate(read_pages(pdf_path), range(first, last + 1), language)
    report["model"] = model
    output_dir = Path("data/eval")
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    output_path = output_dir / f"{model.replace(':', '-')}_{stamp}.json"
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"saved {output_path}")