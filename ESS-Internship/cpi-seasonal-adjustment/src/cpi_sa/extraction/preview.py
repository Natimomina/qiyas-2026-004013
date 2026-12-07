"""Render a PDF page with the extracted value highlighted, so a reviewer can compare table and PDF."""
from __future__ import annotations

from pathlib import Path

import pymupdf


def render_page(pdf_path: Path, page: int, bbox: tuple[float, float, float, float] | None = None, zoom: float = 1.6) -> bytes:
    doc = pymupdf.open(str(pdf_path))
    try:
        pg = doc[page - 1]
        if bbox:
            r = pymupdf.Rect(*bbox)
            pg.draw_rect(r + (-2, -2, 2, 2), color=(0.85, 0.1, 0.1), width=1.6)
        pix = pg.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
        return pix.tobytes("png")
    finally:
        doc.close()
