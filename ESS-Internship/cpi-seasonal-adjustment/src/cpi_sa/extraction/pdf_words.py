"""Low-level PDF reading with PyMuPDF (word level, with coordinates).

Why word level: PyMuPDF's and pdfplumber's built-in table finders split numbers such as
"14.4" into fragments on the ESS PDFs, but the underlying words are intact and keep their
x/y positions. We therefore rebuild the tables ourselves from word positions.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import pymupdf


@dataclass(frozen=True)
class Word:
    page: int      # 1-based
    x0: float
    y0: float
    x1: float
    y1: float
    text: str


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_pages(path: Path) -> list[list[Word]]:
    """Return words for every page, in reading order of PyMuPDF."""
    doc = pymupdf.open(str(path))
    pages: list[list[Word]] = []
    for pno, page in enumerate(doc, start=1):
        words = [Word(pno, *w[:4], w[4]) for w in page.get_text("words")]
        pages.append(words)
    doc.close()
    return pages


def page_text_stats(path: Path) -> list[int]:
    """Number of text characters per page (0 would suggest a scanned page needing OCR)."""
    doc = pymupdf.open(str(path))
    out = [len(p.get_text().strip()) for p in doc]
    doc.close()
    return out


def flat_text(words: list[Word]) -> str:
    """Page text with no spaces, used to find captions even when letters are fused."""
    return re.sub(r"\s+", "", "".join(w.text for w in words))
