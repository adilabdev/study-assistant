import re

from app.ai_engine.provider import generate
from app.question_intelligence.generator import SAME_LANGUAGE

MAP_PROMPT = """These lines say what each page of a lecture note teaches.

{lines}

Write a short study map:
- First, one sentence: what the whole document teaches.
- Then 3 to 8 sections of consecutive pages, one per line, like: p. 3-7: what this part teaches
Use only the information in the lines. Write in {language}. No other text.
"""

DETAIL_PROMPT = """Summarize pages {first}-{last} of a lecture note for a student, in {language}.

{text}

Use these headings, translated:
Question: the question these pages answer, one sentence.
Key points: at most 4 short bullets with the rules or claims.
Example: at most 2 sentences, only if the pages contain an example. Copy its result, do not calculate.
Missing: what is mentioned but not explained, one sentence.

At most 120 words. Use only what the pages say. Leave out a heading if you have nothing for it.
"""

MAX_CHARS = 6000
MIN_CHARS = 200


def section_ranges(course_map: str, page_count: int) -> list[tuple[int, int]]:
    found = re.findall(r"^\W*(?:p|s|sayfa)\.?\s*(\d+)", course_map, re.MULTILINE | re.IGNORECASE)
    starts = [1] + sorted({int(number) for number in found if 1 < int(number) <= page_count})
    return [(first, after - 1) for first, after in zip(starts, starts[1:] + [page_count + 1])]


def chunks(pages: list[str], first: int, last: int):
    start, text = first, ""
    for number in range(first, last + 1):
        part = f"[page {number}]\n{pages[number - 1].strip()}\n"
        if text and len(text) + len(part) > MAX_CHARS:
            yield start, number - 1, text
            start, text = number, ""
        text += part
    yield start, last, text


def build_course_map(topics: list[tuple[int, str]], pages: list[str], model=generate,
                     language: str = SAME_LANGUAGE, progress=lambda done, total: None) -> str:
    if not topics:
        return ""
    lines = "\n".join(f"p. {page}: {topic}" for page, topic in topics)
    progress(0, 1)
    overview = model(MAP_PROMPT.format(lines=lines, language=language)).strip().replace("**", "")
    sections = [section for first, last in section_ranges(overview, len(pages))
                for section in chunks(pages, first, last) if len(section[2]) >= MIN_CHARS]
    parts = [overview]
    for done, (start, end, text) in enumerate(sections):
        progress(done, len(sections))
        detail = model(DETAIL_PROMPT.format(first=start, last=end, text=text, language=language))
        parts.append(f"--- p. {start}-{end} ---\n{detail.strip().replace('**', '')}")
    progress(len(sections), len(sections))
    return "\n\n".join(parts)