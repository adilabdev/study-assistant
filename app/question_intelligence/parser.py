import re
import sys
from pathlib import Path

from app.document_intelligence.reader import read_pages
from app.schemas import ExistingQuestion

PAGE_NUMBER = re.compile(r"^\s*\d+\s*$", re.MULTILINE)
QUESTION_START = re.compile(r"^\s*(\d+)\.(?!\d)\s*", re.MULTILINE)
OPTION_MARK = re.compile(r"(?<!\S)[A-E]\)")


def clean(text: str) -> str:
    return " ".join(text.split())


def parse_questions(text: str) -> list[ExistingQuestion]:
    text = PAGE_NUMBER.sub("", text)
    pieces = QUESTION_START.split(text)
    questions = []
    for number, block in zip(pieces[1::2], pieces[2::2]):
        stem, *options = [clean(part) for part in OPTION_MARK.split(block)]
        questions.append(ExistingQuestion(int(number), stem, options))
    return questions


if __name__ == "__main__":
    full_text = "\n".join(read_pages(Path(sys.argv[1])))
    questions = parse_questions(full_text)
    print(f"{len(questions)} questions found")
    for question in questions:
        if len(question.options) != 5:
            print(f"check question {question.number}: {len(question.options)} options")