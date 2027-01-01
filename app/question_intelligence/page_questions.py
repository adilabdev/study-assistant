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
TOPIC: one sentence saying what this page teaches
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


def split_topic(reply: str) -> tuple[str, str]:
    topic, rest = "", []
    for line in reply.splitlines():
        clean = line.strip().replace("**", "")
        if clean.upper().startswith("TOPIC:"):
            topic = clean[len("TOPIC:"):].strip()
        else:
            rest.append(line)
    return topic, "\n".join(rest).strip()


def words(text: str) -> str:
    return " " + " ".join(re.findall(r"\w+", text.casefold().replace("\u0307", ""))) + " "


MIN_SHARED = 0.7


def is_close(part: str, page_text: str) -> bool:
    """True if one sentence of the page shares most word stems with the answer."""
    part_words = words(part).split()
    if len(part_words) < 4:
        return False
    numbers = {word for word in part_words if any(char.isdigit() for char in word)}
    sentences = re.split(r"(?<=[.!?])\s+|[●○•▪➢❖■]", " ".join(page_text.split()))
    for sentence in sentences:
        found = words(sentence).split()
        stems = {word[:5] for word in found}
        shared = sum(word[:5] in stems for word in part_words) / len(part_words)
        if numbers <= set(found) and shared >= MIN_SHARED:
            return True
    return False


POINTS_AT_PAGE = re.compile(
    r"\b(aşağıdaki|yukarıdaki|bu (hasta|sayfa|örnek|işlem)\w*|the following|shown (above|below))\b",
    re.IGNORECASE)


def to_page_question(item: dict, page_text: str, page_number: int) -> Question:
    text = re.sub(r"^(soru|question)\s*\d*\s*:\s*", "", str(item["question"]).strip(), flags=re.IGNORECASE)
    if POINTS_AT_PAGE.search(text):
        raise ValueError(f"question points at something the student cannot see | Q: {text}")
    parts = [str(part).strip().rstrip(".") for part in item["answer"] if words(str(part)).strip()]
    if not parts:
        raise ValueError(f"no answer | Q: {text}")
    page = words(page_text)
    missing = [part for part in parts if words(part) not in page and not is_close(part, page_text)]
    if missing:
        raise ValueError(f"answer is not on the page | Q: {text} | A: {missing}")
    if len(parts) == 1 and words(parts[0]) in words(text):
        raise ValueError(f"question gives away the answer | Q: {text}")
    answer = "\n".join(part if words(part) in page else f"{part} (~)" for part in parts)
    return Question(text, answer, page_number, page_text.strip())


def ask_about(page_text: str, page_number: int, model=generate,
                            language: str = SAME_LANGUAGE, limit: int = 5, topics: list | None = None):
    reply = model(PROMPT.format(page=page_text, limit=limit, language=language)).strip()
    topic, reply = split_topic(reply)
    if topic and topics is not None:
        topics.append((page_number, topic))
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


MIN_OVERLAP_STEMS = 8


def stems(text: str) -> set:
    return {word[:5] for word in words(text.replace("(~)", "")).split()}


def drop_overlaps(questions: list) -> list:
    """Drop a question whose long answer is mostly inside another question's answer."""
    kept = []
    for question in sorted(questions, key=lambda item: -len(stems(item.answer))):
        new = stems(question.answer)
        if len(new) >= MIN_OVERLAP_STEMS and any(
                len(new & stems(other.answer)) / len(new) >= 0.8 for other in kept):
            continue
        kept.append(question)
    return [question for question in questions if question in kept]

MAX_PIECE = 1500


def split_page(text: str, size: int = MAX_PIECE) -> list[str]:
    pieces, current = [], ""
    for line in text.splitlines(keepends=True):
        current += line
        if len(current) >= size and line.rstrip().endswith((".", "!", "?")):
            pieces.append(current)
            current = ""
    if pieces and len(current) < size // 3:
        pieces[-1] += current
    elif current:
        pieces.append(current)
    return pieces


def generate_page_questions(page_text: str, page_number: int, model=generate,
                            language: str = SAME_LANGUAGE, limit: int = 5, topics: list | None = None):
    accepted, rejected, found = [], [], []
    for piece in split_page(page_text):
        good, bad = ask_about(piece, page_number, model, language, limit, found)
        accepted += good
        rejected += bad
    if found and topics is not None:
        topics.append((page_number, " ".join(topic for _, topic in found)))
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