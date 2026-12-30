import json
import re
import sys
from pathlib import Path

from app.ai_engine.provider import generate
from app.document_intelligence.reader import read_pages
from app.schemas import Question

PROMPT = """Write 3 multiple-choice study questions using ONLY the text below.

Each question has 5 different options and exactly one correct answer.
"answer" is the full text of the correct option.
"evidence" is one sentence copied word for word from the text that proves the answer.
Reply with a JSON list only, in this shape:
[{{"question": "...", "options": ["...", "...", "...", "...", "..."], "answer": "...", "evidence": "..."}}]

TEXT:
{text}

Write every question and option in {language}.
Do not translate the evidence.
Wrong options must be believable and similar in form to the correct one.

"""
OPTION_PREFIX = re.compile(r"^[A-E]\)\s*")
MIN_EVIDENCE_LENGTH = 20

SAME_LANGUAGE = "the same language as the text"

def extract_json_list(reply: str) -> list:
    start, end = reply.find("["), reply.rfind("]")
    if start == -1 or end == -1:
        raise ValueError("reply has no JSON list")
    return json.loads(reply[start:end + 1])


def normalize(text: str) -> str:
    return " ".join(text.split()).casefold()


def to_question(item: dict, page_text: str, page_number: int) -> Question:
    options = [OPTION_PREFIX.sub("", option.strip()) for option in item["options"]]
    answer = OPTION_PREFIX.sub("", item["answer"].strip())
    if len(answer) == 1 and answer in "ABCDE" and answer not in options:
        answer = options["ABCDE".index(answer)]
    evidence = item["evidence"].strip()
    if len(options) != 5 or len(set(options)) != 5:
        raise ValueError("needs 5 different options")
    if len(evidence) < MIN_EVIDENCE_LENGTH or normalize(evidence) not in normalize(page_text):
        raise ValueError("evidence is not in the page")
    return Question(item["question"], answer, page_number, evidence, options)


def generate_questions(page_text: str, page_number: int, model=generate, language: str = SAME_LANGUAGE):
    reply = model(PROMPT.format(text=page_text, language=language))
    try:
        items = extract_json_list(reply)
    except ValueError as error:
        return [], [str(error)]
    accepted, rejected = [], []
    for item in items:
        try:
            accepted.append(to_question(item, page_text, page_number))
        except (KeyError, TypeError, AttributeError, ValueError) as error:
            rejected.append(str(error))
    return accepted, rejected


if __name__ == "__main__":
    pdf_path, page_number = Path(sys.argv[1]), int(sys.argv[2])
    page_text = read_pages(pdf_path)[page_number - 1]
    language = sys.argv[3] if len(sys.argv) > 3 else SAME_LANGUAGE
    accepted, rejected = generate_questions(page_text, page_number, language=language)
    for question in accepted:
        print(f"\n{question.text}")
        for letter, option in zip("ABCDE", question.options):
            print(f"  {letter}) {option}")
        print(f"  answer: {question.answer}")
        print(f"  evidence (page {question.page}): {question.evidence}")
    print(f"\naccepted: {len(accepted)}, rejected: {len(rejected)}")
    for reason in rejected:
        print(f"  - {reason}")