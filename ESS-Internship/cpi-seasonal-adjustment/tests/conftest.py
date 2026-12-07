from pathlib import Path

import pytest

from cpi_sa.utils.config import DATA_RAW

REAL_PDFS = sorted(Path(DATA_RAW).glob("*.pdf"))


def pytest_collection_modifyitems(config, items):
    if REAL_PDFS:
        return
    skip = pytest.mark.skip(reason="no ESS PDFs in data/raw/ess_bulletins")
    for item in items:
        if "integration" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(scope="session")
def parsed():
    """Parse every real bulletin once per test session."""
    from cpi_sa.extraction.bulletin_parser import parse_bulletin
    return {p.name: parse_bulletin(p) for p in REAL_PDFS}
