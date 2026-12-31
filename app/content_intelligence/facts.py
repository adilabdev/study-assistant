import re

CITATION = re.compile(r"\([^()]*\d{4};\d+[^()]*\)")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
MIN_FACT_LENGTH = 40


def split_sentences(text: str) -> list[str]:
    sentences = []
    for block in text.split("•"):
        parts = []
        for part in SENTENCE_END.split(block.strip()):
            if parts and part[:1].islower():
                parts[-1] += " " + part
            else:
                parts.append(part)
        sentences.extend(parts)
    return sentences


def extract_facts(page_text: str) -> list[str]:
    text = " ".join(page_text.split())
    text = CITATION.sub("", text)
    pieces = [piece.strip() for piece in split_sentences(text)]
    return [piece for piece in pieces if len(piece) >= MIN_FACT_LENGTH]