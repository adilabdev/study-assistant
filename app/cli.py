import sys
from pathlib import Path

from app.document_intelligence.reader import read_pages
from app.question_intelligence.generator import SAME_LANGUAGE
from app.question_intelligence.open_questions import generate_open_questions

MIN_PAGE_LENGTH = 50


def format_question(number: int, question) -> str:
    return (f"## {number}. {question.text}\n\n"
            f"**A:** {question.answer}\n\n"
            f"*p. {question.page}:* {question.evidence}\n\n")


def build_study_file(pdf_path: Path, output_path: Path, language: str = SAME_LANGUAGE,
                     generate_page=generate_open_questions, read=read_pages) -> int:
    pages = read(pdf_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(f"# {pdf_path.stem}\n\n", encoding="utf-8")
    count = 0
    for page_number, page_text in enumerate(pages, start=1):
        if len(page_text.strip()) < MIN_PAGE_LENGTH:
            print(f"page {page_number}/{len(pages)}: skipped, not enough text")
            continue
        try:
            accepted, rejected = generate_page(page_text, page_number, language=language)
        except OSError as error:
            print(f"page {page_number}/{len(pages)}: model error: {error}")
            continue
        with output_path.open("a", encoding="utf-8") as file:
            for question in accepted:
                count += 1
                file.write(format_question(count, question))
        print(f"page {page_number}/{len(pages)}: {len(accepted)} questions, {len(rejected)} rejected")
    return count


if __name__ == "__main__":
    pdf_path = Path(sys.argv[1])
    language = sys.argv[2] if len(sys.argv) > 2 else SAME_LANGUAGE
    output_path = Path("data/output") / f"{pdf_path.stem}.md"
    total = build_study_file(pdf_path, output_path, language)
    print(f"{total} questions saved to {output_path}")