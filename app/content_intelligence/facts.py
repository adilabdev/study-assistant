import re

CITATION = re.compile(r"\([^()]*\d{4};\d+[^()]*\)")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+|•")
MIN_FACT_LENGTH = 40


def extract_facts(page_text: str) -> list[str]:
    text = " ".join(page_text.split())
    text = CITATION.sub("", text)
    pieces = [piece.strip() for piece in SENTENCE_END.split(text)]
    return [piece for piece in pieces if len(piece) >= MIN_FACT_LENGTH]