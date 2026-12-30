from pathlib import Path

import pymupdf


def render_pages(pdf_path: Path, output_dir: Path, dpi: int = 150) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    image_paths = []
    with pymupdf.open(pdf_path) as document:
        for number, page in enumerate(document, start=1):
            image_path = output_dir / f"page_{number}.png"
            page.get_pixmap(dpi=dpi).save(image_path)
            image_paths.append(image_path)
    return image_paths