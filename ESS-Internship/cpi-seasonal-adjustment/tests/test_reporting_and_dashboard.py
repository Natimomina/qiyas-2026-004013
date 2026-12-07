import io

import pandas as pd
import pytest
from openpyxl import load_workbook

from cpi_sa.utils.config import PROJECT_ROOT
from cpi_sa.reporting.exports import build_pdf_report, datasets_to_excel


def test_excel_has_readme_and_sheets():
    wb = load_workbook(io.BytesIO(datasets_to_excel({"a": pd.DataFrame({"x": [1, 2]})})))
    assert wb.sheetnames == ["README", "a"]
    assert "Not official ESS" in str(wb["README"]["A6"].value) or any("ESS" in str(c.value) for c in wb["README"]["A"])


def test_pdf_report_builds():
    docs = pd.DataFrame([dict(file_name="a.pdf", bulletin_ref_month="2025-09", n_pages=13, layout_family="EFY2018 series")])
    cons = pd.DataFrame(dict(ref_month=["2025-09"], indicator=["general"], measure=["yoy_inflation_pct"], value=[13.2]))
    iss = pd.DataFrame(dict(severity=["warning"], check_id=["x"]))
    pdf = build_pdf_report(documents=docs, consolidated=cons, issues=iss, suitability=[], adjustment_summary="none")
    assert pdf[:5] == b"%PDF-" and len(pdf) > 2000


@pytest.mark.integration
@pytest.mark.parametrize("page", ["overview", "analysis", "seasonal", "documents", "extraction", "validation", "reports", "about"])
def test_dashboard_pages_run_without_exceptions(page):
    from streamlit.testing.v1 import AppTest
    from cpi_sa.pipeline import process_folder
    from cpi_sa.utils.config import DB_PATH
    if not DB_PATH.exists():
        process_folder()
    at = AppTest.from_file(str(PROJECT_ROOT / "dashboard" / "views" / f"{page}.py"), default_timeout=120).run()
    assert not at.exception, [str(e.value)[:200] for e in at.exception]
