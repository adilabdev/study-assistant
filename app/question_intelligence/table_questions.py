import re
import sys

import pymupdf

from app.schemas import Question

MAX_EMPTY_RATIO = 0.3
MIN_CODE_LINES = 3
RUNNING_TIME = re.compile(r"T\(n\)\s*=\s*[^\n|]+")


def looks_like_code(text: str) -> bool:
    return sum(line.strip().endswith((";", "{", "}")) for line in text.splitlines()) >= MIN_CODE_LINES


def code_questions(rows: list[list], page_number: int) -> list[Question]:
    cells = [cell for row in rows for cell in row if cell]
    code = next((cell.strip() for cell in cells if looks_like_code(cell)), None)
    result = next((match.group().strip() for cell in cells if (match := RUNNING_TIME.search(cell))), None)
    if not code or not result:
        return []
    return [Question(f"T(n) = ?\n\n{code}", result, page_number, f"{code}\n{result}")]


def clean(cell) -> str:
    return " ".join((cell or "").replace("\u200b", "").split())


def split_header(rows: list[list]) -> tuple[list[str], list[list[str]]]:
    top, previous = [], ""
    for cell in rows[0]:
        previous = previous if cell is None else clean(cell)
        top.append(previous)
    headers, body = top, rows[1:]
    while body and not clean(body[0][0]) and any(clean(cell) for cell in body[0]):
        headers = [f"{name} {clean(cell)}".strip() for name, cell in zip(headers, body[0])]
        body = body[1:]
    return headers, [[clean(cell) for cell in row] for row in body if any(clean(cell) for cell in row)]


def questions_from_table(rows: list[list], page_number: int) -> list[Question]:
    if any(";" in clean(cell) for row in rows for cell in row):
        return code_questions(rows, page_number)
    if len(rows) < 2 or len(rows[0]) < 2:
        return []
    headers, body = split_header(rows)
    cells = [cell for row in body for cell in row]
    if not cells or cells.count("") / len(cells) > MAX_EMPTY_RATIO:
        return []
    evidence = "\n".join(" | ".join(row) for row in [headers, *body])
    questions = []
    for row in body:
        if not all(row):
            continue
        label, values = row[0], row[1:]
        if len(values) == 1:
            text = f"{headers[0]}: {label} → {headers[1]}?"
            answer = values[0]
        else:
            text = f"{label}: {' / '.join(headers[1:])}?"
            answer = "; ".join(f"{name}: {value}" for name, value in zip(headers[1:], values))
        questions.append(Question(text, answer, page_number, evidence))
    return questions


def generate_table_questions(pdf_path, page_number: int) -> list[Question]:
    with pymupdf.open(pdf_path) as document:
        tables = document[page_number - 1].find_tables().tables
        return [question for table in tables
                for question in questions_from_table(table.extract(), page_number)]


if __name__ == "__main__":
    for question in generate_table_questions(sys.argv[1], int(sys.argv[2])):
        print(f"\nQ: {question.text}\nA: {question.answer}")