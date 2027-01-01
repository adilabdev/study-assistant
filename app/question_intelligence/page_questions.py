import re
import sys
from pathlib import Path

from app.ai_engine.provider import generate
from app.document_intelligence.tables import read_pages_with_tables
from app.question_intelligence.generator import SAME_LANGUAGE
from app.schemas import Question

PROMPT = """You are a teacher preparing exam questions from one page of lecture notes.

PAGE:
{page}

Write study questions about the important information on this page.

Rules:
- A student who has not seen the page must understand what is asked. Use the page title to name the topic. Never write "this" or "these".
- Ask in natural, clear wording. Do not just turn a sentence into a question.
- If the page has a list (criteria, steps, reasons, advantages, types), ask ONE question for the whole list and give every item.
- If the page shows code, name the function in every question. Ask what it does or its running time, never about a single line.
- TABLE sections show a table row by row. Ask questions that compare rows or columns, and name what is compared.
- No yes/no questions. Ignore author names, page numbers, menus and tables of contents.
- Copy each answer item word for word from the page.
- At most {limit} questions. If there is nothing worth asking, reply NONE.

Write the questions in {language}.
Reply in exactly this format, with no other text:
Q: the question
- first answer item
- second answer item

Q: the next question
- answer item
"""


ITEM_MARK = re.compile(r"^(?:(?:[-*•–—→\uf07d]|\d+[.)]|A:|Answer:|Cevap:)\s*)+")


def parse_reply(reply: str) -> list[dict]:
    items = []
    for line in reply.splitlines():
        line = line.strip().replace("**", "")
        if "Q:" in line[:8]:
            items.append({"question": line.split("Q:", 1)[1].strip(), "answer": []})
        elif line.endswith("?") and not line.startswith(("-", "*", "•")):
            items.append({"question": ITEM_MARK.sub("", line), "answer": []})
        elif items:
            item = ITEM_MARK.sub("", line).strip()
            if item:
                items[-1]["answer"].append(item)
    return items


def words(text: str) -> str:
    return " " + " ".join(re.findall(r"\w+", text.casefold())) + " "


def to_page_question(item: dict, page_text: str, page_number: int) -> Question:
    text = str(item["question"]).strip()
    parts = [str(part).strip().rstrip(".") for part in item["answer"] if words(str(part)).strip()]
    if not parts:
        raise ValueError(f"no answer | Q: {text}")
    missing = [part for part in parts if words(part) not in words(page_text)]
    if missing:
        raise ValueError(f"answer is not on the page | Q: {text} | A: {missing}")
    if len(parts) == 1 and words(parts[0]) in words(text):
        raise ValueError(f"question gives away the answer | Q: {text}")
    return Question(text, "; ".join(parts), page_number, " ".join(page_text.split()))


def generate_page_questions(page_text: str, page_number: int, model=generate,
                            language: str = SAME_LANGUAGE, limit: int = 5):
    reply = model(PROMPT.format(page=page_text, limit=limit, language=language)).strip()
    items = parse_reply(reply)
    if not items and reply != "NONE":
        return [], [f"unreadable reply: {reply[:500]}"]
    accepted, rejected = [], []
    for item in items[:limit]:
        try:
            accepted.append(to_page_question(item, page_text, page_number))
        except ValueError as error:
            rejected.append(str(error))
    if rejected and not accepted:
        rejected.append(f"model reply: {reply[:800]}")
    return accepted, rejected


if __name__ == "__main__":
    pdf_path, page_number = Path(sys.argv[1]), int(sys.argv[2])
    language = sys.argv[3] if len(sys.argv) > 3 else SAME_LANGUAGE
    page_text = read_pages_with_tables(pdf_path)[page_number - 1]
    accepted, rejected = generate_page_questions(page_text, page_number, language=language)
    for question in accepted:
        print(f"\nQ: {question.text}\nA: {question.answer}")
    for reason in rejected:
        print(f"\nrejected: {reason}")