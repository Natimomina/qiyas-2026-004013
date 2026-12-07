import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from components import ui  # noqa: E402
from cpi_sa.adjustment.gate import assess_series  # noqa: E402
from cpi_sa.analysis.series import candidate_series, series_kind, to_monthly_series  # noqa: E402

ui.setup("Overview", "Status of the CPI bulletin processing pipeline and what the data can support.")
d = ui.load_all()
docs, eff, cons, iss = d["docs"], d["eff"], d["cons"], d["issues"]

if docs.empty:
    ui.empty_state("No bulletins processed yet", "Go to <b>Documents</b> to upload ESS CPI PDFs, or process the bulletins already in <code>data/raw/ess_bulletins</code>.")
    st.stop()

processed = int((docs.status == "processed").sum())
validated = int(eff.review_status.isin(["approve", "correct"]).sum())
months = sorted(cons.ref_month.unique()) if not cons.empty else []
eligible = 0
for ind, meas in candidate_series(cons):
    s = to_monthly_series(cons, ind, meas)
    if assess_series(s, series_kind(meas), f"{ind}:{meas}").decision == "eligible_x13":
        eligible += 1
ui.kpi_row([("Uploaded bulletins", str(len(docs)), f"{int((docs.status == 'failed').sum())} failed"),
            ("Processed", str(processed), "text layer read, no OCR needed" if not docs.needs_ocr.any() else "some pages need OCR"),
            ("Extracted observations", f"{len(eff):,}", "every value traced to PDF page"),
            ("Reviewed and validated", f"{validated:,}", "approved or corrected by an expert reviewer."),
            ])
st.write("")
ui.kpi_row([("Indicator series", str(len(candidate_series(cons))), "monthly series in the bulletins"),
            ("Historical range", f"{months[0]} to {months[-1]}" if months else "n/a", f"{len(months)} months, from tables in the PDFs"),
            ("Eligible for seasonal adjustment", str(eligible), "needs 36+ monthly index levels"),
            ("Open validation flags", str(int((iss.severity != 'info').sum())) if not iss.empty else "0", "warnings and errors to review")])
st.write("")

if eligible == 0:
    ui.banner("warn", "<b>Seasonal adjustment is not possible with the supplied bulletins.</b> They print inflation rates and a 12-month "
                      "moving-average index, but no monthly CPI index levels, and cover only "
                      f"{len(months)} months.")

left, right = st.columns([3, 2])
with left:
    st.subheader("Published year-on-year inflation")
    fig = go.Figure()
    for ind, color in [("general", ui.PALETTE["general"]), ("food", ui.PALETTE["food"]), ("non_food", ui.PALETTE["non_food"])]:
        s = to_monthly_series(cons, ind, "yoy_inflation_pct")
        if not s.empty:
            fig.add_trace(go.Scatter(x=[p.to_timestamp() for p in s.index], y=s.values, name=ui.INDICATOR_LABELS[ind], mode="lines+markers",
                                     line=dict(color=color, width=2.4), marker=dict(size=5)))
    fig.update_yaxes(title="% change on same month a year earlier")
    st.plotly_chart(ui.plotly_layout(fig), width="stretch")
with right:
    st.subheader("Recent processing activity")
    recent = docs.sort_values("processed_at", ascending=False).head(6)[["file_name", "bulletin_ref_month", "status", "n_observations"]]
    recent.columns = ["Bulletin", "Month", "Status", "Values"]
    st.dataframe(recent, hide_index=True, width="stretch")
    st.caption("Publication series found: " + ", ".join(sorted(docs.layout_family.dropna().unique())))
