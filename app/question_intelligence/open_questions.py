import json
import sys
from pathlib import Path

from app.ai_engine.provider import generate
from app.content_intelligence.facts import extract_facts
from app.document_intelligence.reader import read_pages
from app.question_intelligence.generator import SAME_LANGUAGE, normalize
from app.schemas import Question

PROMPT = """SENTENCE:
{fact}

Write one short study question that this sentence answers.
The answer must be a short phrase copied word for word from the sentence.
The question must be clear without seeing the sentence and must not contain the answer.
Write the question in {language}.
Reply with JSON only: {{"question": "...", "answer": "..."}}
"""
MAX_ANSWER_WORDS = 12


def make_open_question(fact: str, page_number: int, model=generate, language: str = SAME_LANGUAGE) -> Question:
    reply = model(PROMPT.format(fact=fact, language=language))
    item = json.loads(reply[reply.find("{"):reply.rfind("}") + 1])
    text, answer = str(item["question"]).strip(), str(item["answer"]).strip().rstrip(".")
    if normalize(answer) not in normalize(fact):
        raise ValueError("answer is not in the sentence")
    if len(answer.split()) > MAX_ANSWER_WORDS:
        raise ValueError("answer is too long")
    if normalize(answer) in normalize(text):
        raise ValueError("question gives away the answer")
    return Question(text, answer, page_number, fact)


if __name__ == "__main__":
    pdf_path, page_number = Path(sys.argv[1]), int(sys.argv[2])
    language = sys.argv[3] if len(sys.argv) > 3 else SAME_LANGUAGE
    facts = extract_facts(read_pages(pdf_path)[page_number - 1])
    print(f"{len(facts)} facts found, using the first 3")
    for fact in facts[:3]:
        try:
            question = make_open_question(fact, page_number, language=language)
            print(f"\nQ: {question.text}\nA: {question.answer}\nfrom: {fact}")
        except (KeyError, ValueError) as error:
            print(f"\nrejected ({error}): {fact}")
