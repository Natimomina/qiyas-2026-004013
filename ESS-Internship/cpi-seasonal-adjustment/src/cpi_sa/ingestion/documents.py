"""Upload validation and registration of bulletin PDFs."""
from __future__ import annotations

import shutil
from pathlib import Path

import pymupdf

from cpi_sa.extraction.pdf_words import sha256_of
from cpi_sa.utils.config import DATA_RAW, get_logger

log = get_logger("cpi_sa.ingestion")
MAX_MB = 50


class InvalidPdfError(ValueError):
    pass


def validate_pdf(path: Path) -> dict:
    """Check that a file is a readable PDF with at least one page. Raises InvalidPdfError otherwise."""
    path = Path(path)
    if path.suffix.lower() != ".pdf":
        raise InvalidPdfError(f"{path.name}: not a .pdf file")
    if not path.exists() or path.stat().st_size == 0:
        raise InvalidPdfError(f"{path.name}: file is empty or missing")
    if path.stat().st_size > MAX_MB * 1024 * 1024:
        raise InvalidPdfError(f"{path.name}: larger than {MAX_MB} MB")
    with path.open("rb") as fh:
        if fh.read(5) != b"%PDF-":
            raise InvalidPdfError(f"{path.name}: does not start with a PDF header")
    try:
        doc = pymupdf.open(str(path))
        n = len(doc)
        doc.close()
    except Exception as exc:  # noqa: BLE001 - library raises various types
        raise InvalidPdfError(f"{path.name}: cannot be opened ({exc})") from exc
    if n == 0:
        raise InvalidPdfError(f"{path.name}: has no pages")
    return {"file_name": path.name, "n_pages": n, "sha256": sha256_of(path)}


def register_upload(src: Path, raw_dir: Path = DATA_RAW) -> tuple[Path, bool]:
    """Copy an uploaded PDF into the raw folder WITHOUT altering it.

    Returns (stored_path, is_new). If a file with identical content already exists it is reused;
    if the same name has different content, a numeric suffix is added so nothing is overwritten.
    """
    info = validate_pdf(src)
    raw_dir.mkdir(parents=True, exist_ok=True)
    for existing in raw_dir.glob("*.pdf"):
        if sha256_of(existing) == info["sha256"]:
            return existing, False
    target = raw_dir / Path(src).name
    k = 1
    while target.exists():
        target = raw_dir / f"{Path(src).stem}__{k}{Path(src).suffix}"
        k += 1
    shutil.copyfile(src, target)
    log.info("Stored upload %s", target.name)
    return target, True
