import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from components import ui  # noqa: E402
from cpi_sa.adjustment.gate import assess_series  # noqa: E402
from cpi_sa.analysis.series import candidate_series, series_kind, to_monthly_series  # noqa: E402
from cpi_sa.reporting.exports import build_pdf_report, datasets_to_excel  # noqa: E402

ui.setup("Reports and downloads", "Validated datasets, consolidated series and a PDF summary with methodology and sources.")
d = ui.load_all()
if d["docs"].empty:
    ui.empty_state("Nothing to export", "Process bulletins on the <b>Documents</b> page first.")
    st.stop()
ui.banner("warn", "Exports are experimental working files. They are not official ESS statistics.")
eff, cons, iss, docs = d["eff"], d["cons"], d["issues"], d["docs"]
obs_out = eff.drop(columns=["x0", "y0", "x1", "y1"], errors="ignore")
cons_out = cons.copy()
wide = cons.pivot_table(index="ref_month", columns=["indicator", "measure"], values="value").reset_index()
wide.columns = ["ref_month"] + ["_".join(c) for c in wide.columns[1:]]

c1, c2 = st.columns(2)
with c1:
    st.subheader("Datasets")
    st.download_button("Validated observations (CSV)", obs_out.to_csv(index=False).encode(), "cpi_observations.csv", "text/csv")
    st.download_button("Consolidated monthly series, long (CSV)", cons_out.to_csv(index=False).encode(), "cpi_series_long.csv", "text/csv")
    st.download_button("Consolidated monthly series, wide (CSV)", wide.to_csv(index=False).encode(), "cpi_series_wide.csv", "text/csv")
    st.download_button("Validation issues (CSV)", iss.to_csv(index=False).encode(), "cpi_validation_issues.csv", "text/csv")
    xl = datasets_to_excel({"observations": obs_out, "series_long": cons_out, "series_wide": wide, "issues": iss, "documents": docs})
    st.download_button("Everything (Excel workbook)", xl, "cpi_export.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")
with c2:
    st.subheader("PDF analysis report")
    suits = []
    for ind, meas in candidate_series(cons):
        suits.append(assess_series(to_monthly_series(cons, ind, meas), series_kind(meas), ui.label(ind, meas)).as_dict())
    chart = {ui.INDICATOR_LABELS[i]: to_monthly_series(cons, i, "yoy_inflation_pct") for i in ("general", "food", "non_food")}
    pdf = build_pdf_report(documents=docs, consolidated=cons, issues=iss, suitability=suits,
                           adjustment_summary="No seasonally adjusted series was produced from the supplied ESS bulletins: they contain rates and a moving-average index "
                                              "rather than monthly index levels, and cover fewer than 36 months. See the suitability table below.",
                           series_for_chart=chart)
    st.download_button("Download PDF report", pdf, "cpi_report.pdf", "application/pdf", type="primary")
    st.caption("Includes methodology, reporting period, data sources, processing date, validation summary and suitability decisions.")
    runs = d["runs"]
    st.subheader("Saved adjustment runs")
    if runs.empty:
        st.caption("No adjustment has been run and saved. Because no ESS series is eligible, there are no original-versus-adjusted comparison files yet.")
    else:
        st.dataframe(runs[["run_id", "created_at", "series_key", "data_source", "method", "status", "label"]], hide_index=True, width="stretch")
