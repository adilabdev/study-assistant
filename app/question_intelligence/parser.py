import re
import sys
from pathlib import Path

from app.document_intelligence.reader import read_pages
from app.schemas import ExistingQuestion

PAGE_NUMBER = re.compile(r"^\s*\d+\s*$", re.MULTILINE)
QUESTION_START = re.compile(r"^\s*(\d+)\.\s*", re.MULTILINE)
OPTION_MARK = re.compile(r"(?<!\S)[A-E]\)")


def clean(text: str) -> str:
    return " ".join(text.split())


def find_question_starts(text: str) -> list[re.Match]:
    starts = []
    for match in QUESTION_START.finditer(text):
        if not starts or int(match.group(1)) == int(starts[-1].group(1)) + 1:
            starts.append(match)
    return starts


def parse_questions(text: str) -> list[ExistingQuestion]:
    text = PAGE_NUMBER.sub("", text)
    starts = find_question_starts(text)
    ends = [match.start() for match in starts[1:]] + [len(text)]
    questions = []
    for match, end in zip(starts, ends):
        block = text[match.end():end]
        stem, *options = [clean(part) for part in OPTION_MARK.split(block)]
        questions.append(ExistingQuestion(int(match.group(1)), stem, options))
    return questions

if __name__ == "__main__":
    full_text = "\n".join(read_pages(Path(sys.argv[1])))
    questions = parse_questions(full_text)
    print(f"{len(questions)} questions found")
    for question in questions:
        if len(question.options) != 5:
            print(f"check question {question.number}: {len(question.options)} options")