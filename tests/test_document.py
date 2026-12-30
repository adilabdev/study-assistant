import pymupdf

from app.document_intelligence.highlights import read_highlights
from app.document_intelligence.images import render_pages


def make_pdf(path):
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "important fact")
    page.insert_text((72, 100), "ordinary line")
    page.add_highlight_annot(page.search_for("important fact"))
    document.save(path)
    document.close()


def test_renders_one_image_per_page(tmp_path):
    pdf_path = tmp_path / "sample.pdf"
    make_pdf(pdf_path)

    images = render_pages(pdf_path, tmp_path / "pages")

    assert len(images) == 1
    assert images[0].exists()


def test_reads_only_highlighted_text(tmp_path):
    pdf_path = tmp_path / "sample.pdf"
    make_pdf(pdf_path)

    assert read_highlights(pdf_path) == [(1, "important fact")]