import pymupdf

from app.document_intelligence.reader import read_pages


def format_table(rows: list[list]) -> str:
    lines = []
    for row in rows:
        cells, previous = [], "-"
        for cell in row:
            if cell is not None:
                text = cell.strip()
                previous = (text if ";" in text else " ".join(text.split())) or "-"
            cells.append(previous)
        lines.append(" | ".join(cells))
    return "\n".join(lines)


def read_pages_with_tables(pdf_path) -> list[str]:
    pages = read_pages(pdf_path)
    with pymupdf.open(pdf_path) as document:
        for index, page in enumerate(document):
            for table in page.find_tables().tables:
                pages[index] += "\n\nTABLE:\n" + format_table(table.extract()).replace("\u200b", "")
    return pages