import pymupdf

from app.document_intelligence.reader import clean_text, read_pages

def test_reads_each_page(tmp_path):
    pdf_path = tmp_path / "sample.pdf"
    document = pymupdf.open()
    document.new_page().insert_text((72, 72), "first page")
    document.new_page().insert_text((72, 72), "second page")
    document.save(pdf_path)
    document.close()

    pages = read_pages(pdf_path)

    assert len(pages) == 2
    assert "first page" in pages[0]
    assert "second page" in pages[1]
    


def test_removes_zero_width_space():
    assert clean_text("1.\u200b Question") == "1. Question"