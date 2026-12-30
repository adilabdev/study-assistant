import sys
from pathlib import Path

import pymupdf


def clean_text(text: str) -> str:
    return text.replace("\u200b", "")


def read_pages(pdf_path: Path) -> list[str]:
    with pymupdf.open(pdf_path) as document:
        return [clean_text(page.get_text()) for page in document]

if __name__ == "__main__":
    pages = read_pages(Path(sys.argv[1]))
    for number, text in enumerate(pages, start=1):
        print(f"page {number}: {len(text.strip())} characters")