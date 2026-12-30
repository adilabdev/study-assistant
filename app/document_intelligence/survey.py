from pathlib import Path
from collections import Counter
import pymupdf

INBOX = Path("data/inbox")

for pdf_path in sorted(INBOX.rglob("*.pdf")):
    try:
        with pymupdf.open(pdf_path) as document:
            total = len(document)
            empty = 0
            marks = Counter()
            for page in document:
                if len(page.get_text().strip()) < 50:
                    empty += 1
                for annot in page.annots():
                    marks[annot.type[1]] += 1
        print(f"{pdf_path.name}: pages={total}, no_text={empty}, marks={dict(marks)}")
    except Exception as error:
        print(f"{pdf_path.name}: FAILED ({error})")