import sys
from pathlib import Path

import pymupdf


def read_highlights(pdf_path: Path) -> list[tuple[int, str]]:
    highlights = []
    with pymupdf.open(pdf_path) as document:
        for number, page in enumerate(document, start=1):
            words = page.get_text("words")
            for annot in page.annots(types=[pymupdf.PDF_ANNOT_HIGHLIGHT]):
                text = text_under(annot.vertices, words)
                highlights.append((number, text))
    return highlights


def text_under(vertices: list, words: list) -> str:
    areas = [pymupdf.Quad(vertices[i:i + 4]).rect for i in range(0, len(vertices), 4)]
    found = []
    for x0, y0, x1, y1, word, *_ in words:
        center = pymupdf.Point((x0 + x1) / 2, (y0 + y1) / 2)
        if any(center in area for area in areas):
            found.append(word)
    return " ".join(found)


if __name__ == "__main__":
    highlights = read_highlights(Path(sys.argv[1]))
    print(f"{len(highlights)} highlights found")
    for page_number, text in highlights:
        print(f"page {page_number}: {text}")