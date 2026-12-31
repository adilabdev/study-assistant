import json
import sys
from pathlib import Path

from app.ai_engine.provider import generate
from app.content_intelligence.facts import extract_facts
from app.document_intelligence.reader import read_pages
from app.question_intelligence.generator import SAME_LANGUAGE, normalize
from app.schemas import Question

PROMPT = """CONTEXT (only to understand the sentence):
{context}

SENTENCE:
{fact}

Write one short study question that this sentence answers.

Rules for the question:
- Ask for one specific term, number, cause or result. Never ask a yes/no question.
- It must be clear to someone who sees only the question. Name the subject; never write "this", "these" or "such".
- Keep the years, groups and conditions that the sentence gives.
- It must not contain the answer.

Rules for the answer:
- Copy it word for word from the sentence, at most 8 words.
- Give only the missing information, not the rest of the sentence.

If the sentence is a title or a literature reference, or has nothing worth asking,
reply {{"question": "", "answer": ""}}.

Write the question in {language}.
Reply with JSON only: {{"question": "...", "answer": "..."}}
"""

MAX_ANSWER_WORDS = 12


def make_open_question(fact: str, page_number: int, model=generate, language: str = SAME_LANGUAGE,
                       context: str = "") -> Question:
    reply = model(PROMPT.format(context=context, fact=fact, language=language))
    item = json.loads(reply[reply.find("{"):reply.rfind("}") + 1])
    text, answer = str(item["question"]).strip(), str(item["answer"]).strip().rstrip(".")
    if not answer:
        raise ValueError(f"model gave no answer | Q: {text}")
    if normalize(answer) not in normalize(fact):
        raise ValueError(f"answer is not in the sentence | Q: {text} | A: {answer}")
    if len(answer.split()) > MAX_ANSWER_WORDS:
        raise ValueError(f"answer is too long | Q: {text} | A: {answer}")
    if normalize(answer) in normalize(text):
        raise ValueError(f"question gives away the answer | Q: {text} | A: {answer}")
    return Question(text, answer, page_number, fact)


def generate_open_questions(page_text: str, page_number: int, model=generate,
                            language: str = SAME_LANGUAGE, limit: int = 3):
    facts = extract_facts(page_text)
    accepted, rejected = [], []
    for index, fact in enumerate(facts):
        if len(accepted) + len(rejected) == limit:
            break
        if fact.endswith("?"):
            continue
        context = facts[index - 1] if index > 0 else ""
        try:
            accepted.append(make_open_question(fact, page_number, model, language, context))
        except (KeyError, ValueError) as error:
            rejected.append(f"{error} | from: {fact}")
    return accepted, rejected


if __name__ == "__main__":
    pdf_path, page_number = Path(sys.argv[1]), int(sys.argv[2])
    language = sys.argv[3] if len(sys.argv) > 3 else SAME_LANGUAGE
    page_text = read_pages(pdf_path)[page_number - 1]
    accepted, rejected = generate_open_questions(page_text, page_number, language=language)
    for question in accepted:
        print(f"\nQ: {question.text}\nA: {question.answer}\nfrom: {question.evidence}")
    for reason in rejected:
        print(f"\nrejected: {reason}")