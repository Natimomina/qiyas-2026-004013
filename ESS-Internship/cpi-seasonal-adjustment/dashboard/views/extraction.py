import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from components import ui  # noqa: E402
from cpi_sa.extraction.preview import render_page  # noqa: E402
from cpi_sa.utils.config import DATA_RAW  # noqa: E402
from cpi_sa.validation.checks import flag_observations  # noqa: E402

ui.setup("Extraction and review", "Inspect extracted values, compare them with the PDF page, and record approvals or corrections.")
d = ui.load_all()
eff = d["eff"]
if eff.empty:
    ui.empty_state("No extracted data yet", "Process bulletins on the <b>Documents</b> page first.")
    st.stop()
ui.banner("info", "<b>Check status is rule-based</b> (internal checks and cross-bulletin comparison). No machine-learning model has been trained "
                  "on this data, so no confidence percentages are shown. Original values are never overwritten; corrections are logged.")
eff = flag_observations(eff, d["issues"])

f1, f2, f3, f4 = st.columns(4)
doc = f1.selectbox("Bulletin", ["All"] + sorted(eff.source_file.unique()))
tbl = f2.selectbox("Table", ["All"] + sorted(eff.table_id.unique()))
meas = f3.selectbox("Measure", ["All"] + sorted(eff.measure.unique()))
status = f4.selectbox("Review status", ["All", "unreviewed", "approve", "correct", "flag", "reject"])
q = st.text_input("Search month or item (for example 2025-09 or meat)")
v = eff.copy()
if doc != "All": v = v[v.source_file == doc]
if tbl != "All": v = v[v.table_id == tbl]
if meas != "All": v = v[v.measure == meas]
if status != "All": v = v[v.review_status == status]
only_flag = st.checkbox("Only values with validation flags")
if only_flag: v = v[v.n_flags > 0]
if q:
    v = v[v.ref_month.fillna("").str.contains(q, case=False) | v["item"].fillna("").str.contains(q, case=False) | v.period_printed.fillna("").str.contains(q, case=False)]
v = v.sort_values(["source_file", "table_id", "row_order"])
st.caption(f"{len(v):,} of {len(eff):,} values")
cols = ["source_file", "table_id", "page", "indicator", "item", "measure", "period_printed", "ref_month", "value_original", "effective_value", "review_status", "n_flags"]
shown = v[cols].head(1500).reset_index(drop=True)
ev = st.dataframe(shown, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row", height=330)

rows = ev.selection.rows if ev and ev.selection else []
if not rows:
    st.info("Select a row to see the PDF page and record a review.")
    st.stop()
sel = v.iloc[rows[0]]
left, right = st.columns([3, 2])
with left:
    st.subheader("Source page")
    path = DATA_RAW / sel.source_file
    if path.exists():
        st.image(render_page(path, int(sel.page), (sel.x0, sel.y0, sel.x1, sel.y1)), caption=f"{sel.source_file}, page {int(sel.page)}, table {sel.table_id}; value highlighted in red")
    else:
        st.warning("Original PDF not found in data/raw/ess_bulletins.")
with right:
    st.subheader("Value and review")
    st.write(f"**{ui.label(sel.indicator, sel.measure, sel['item'] or '')}**")
    st.write(f"Printed period: `{sel.period_printed}` &rarr; Gregorian month name **{sel.ref_month}**")
    st.write(f"Raw text in PDF: `{sel.value_raw}`  |  Extracted: **{sel.value_original}**  |  Effective: **{sel.effective_value}**")
    if sel.n_flags:
        ui.banner("warn", f"Validation flags: {sel.flag_detail}")
    with st.form("review"):
        action = st.radio("Decision", ["approve", "correct", "flag", "reject"], horizontal=True)
        newv = st.number_input("Corrected value (only for 'correct')", value=float(sel.value_original), format="%.2f")
        note = st.text_input("Note")
        who = st.text_input("Reviewer", value="intern")
        if st.form_submit_button("Save review", type="primary"):
            try:
                with ui.open_store() as s:
                    s.add_review(sel.obs_id, action, newv if action == "correct" else None, note, who)
                st.success("Saved. The original extracted value is preserved in the audit trail.")
            except Exception as exc:  # noqa: BLE001
                st.error(str(exc))
    with ui.open_store() as s:
        hist = s.df("SELECT created_at, action, corrected_value, note, reviewer FROM reviews WHERE obs_id = ? ORDER BY created_at", [sel.obs_id])
    if not hist.empty:
        st.caption("Review history")
        st.dataframe(hist, hide_index=True, width="stretch")
