import pandas as pd
import pytest

from cpi_sa.database.store import Store
from cpi_sa.ingestion.documents import InvalidPdfError, register_upload, validate_pdf


def test_rejects_bad_uploads(tmp_path):
    (tmp_path / "a.txt").write_text("x")
    (tmp_path / "empty.pdf").write_bytes(b"")
    (tmp_path / "fake.pdf").write_bytes(b"hello world, not a pdf")
    for n in ("a.txt", "empty.pdf", "fake.pdf", "missing.pdf"):
        with pytest.raises(InvalidPdfError):
            validate_pdf(tmp_path / n)


@pytest.mark.integration
def test_register_upload_keeps_original_and_dedupes(tmp_path):
    from tests.conftest import REAL_PDFS
    src = REAL_PDFS[0]
    p1, new1 = register_upload(src, tmp_path)
    p2, new2 = register_upload(src, tmp_path)
    assert new1 and not new2 and p1 == p2
    assert p1.read_bytes() == src.read_bytes()


def make_obs():
    return pd.DataFrame([dict(source_file="a.pdf", bulletin_ref_month="2025-09", table_id="T1", indicator="general", item="",
                              measure="yoy_inflation_pct", period_kind="monthly", period_printed="September EFY2018", ec_year=2018,
                              ec_month=1, ref_month="2025-09", value=13.2, value_raw="13.2", page=2, x0=1.0, y0=2.0, x1=3.0, y1=4.0, row_order=12)])


def test_review_trail_preserves_original(tmp_path):
    s = Store(tmp_path / "t.duckdb")
    s.replace_observations("a.pdf", make_obs())
    oid = s.effective_observations().obs_id[0]
    s.add_review(oid, "correct", 13.5, "typo in PDF?")
    e = s.effective_observations().iloc[0]
    assert e.effective_value == 13.5 and e.value_original == 13.2 and e.review_status == "correct"
    s.add_review(oid, "reject", None, "unusable")
    assert s.effective_observations().review_status[0] == "reject"
    assert len(s.df("select * from reviews")) == 2            # nothing deleted
    s.replace_observations("a.pdf", make_obs())               # reprocessing keeps the audit trail
    assert s.effective_observations().review_status[0] == "reject"
    with pytest.raises(ValueError):
        s.add_review(oid, "correct", None)
    with pytest.raises(ValueError):
        s.add_review(oid, "delete")
    s.close()
