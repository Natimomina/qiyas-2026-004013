import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from components import ui  # noqa: E402
from cpi_sa.analysis.series import coverage, to_monthly_series  # noqa: E402
from cpi_sa.utils.ethiopian_calendar import make_period, ET_MONTHS  # noqa: E402
from cpi_sa.validation.checks import flag_observations  # noqa: E402

ui.setup("Validation", "Missing months, duplicates, differences between bulletins and published-value inconsistencies.")
d = ui.load_all()
iss, eff, cons, docs = d["issues"], d["eff"], d["cons"], d["docs"]
if docs.empty:
    ui.empty_state("No data to validate", "Process bulletins on the <b>Documents</b> page first.")
    st.stop()
ui.banner("info", "A flag means <b>possible problem, needs review</b>. It is not a confirmed data error: If there is a valid reason f or it we can override it.")
c = iss.severity.value_counts()
ui.kpi_row([("Errors", str(int(c.get("error", 0))), "likely unusable"), ("Warnings", str(int(c.get("warning", 0))), "need a expert decision"),
            ("Information", str(int(c.get("info", 0))), "context only"), ("Series months", str(cons.ref_month.nunique() if not cons.empty else 0), "after combining bulletins")])
st.write("")
t1, t2, t3, t4, t5 = st.tabs(["Issues", "Coverage and missing months", "Differences between bulletins", "Calendar mapping", "Bulk approval"])
with t1:
    sev = st.multiselect("Severity", ["error", "warning", "info"], default=["error", "warning"])
    chk = st.multiselect("Check", sorted(iss.check_id.unique()))
    v = iss[iss.severity.isin(sev)]
    if chk: v = v[v.check_id.isin(chk)]
    if v.empty:
        ui.empty_state("No issues match", "Nothing to review with these filters.")
    else:
        st.dataframe(v[["severity", "check_id", "source_file", "table_id", "ref_month", "expected", "observed", "detail"]], hide_index=True, width="stretch")
    st.caption("yoy_mom_identity: published year-on-year and month-on-month rates do not agree with each other (beyond rounding). "
               "Only ESS can say which published value is correct.")
with t2:
    months = sorted(docs.bulletin_ref_month.dropna().unique())
    full = pd.period_range(months[0], months[-1], freq="M").astype(str)
    missing = sorted(set(full) - set(months))
    st.write(f"Bulletins supplied for **{len(months)}** of **{len(full)}** months between {months[0]} and {months[-1]}.")
    ui.banner("ok" if not missing else "warn", "No bulletin months are missing in this range." if not missing else "Missing bulletin months: " + ", ".join(missing))
    rows = []
    from cpi_sa.analysis.series import candidate_series
    for ind, meas in candidate_series(cons):
        cv = coverage(to_monthly_series(cons, ind, meas))
        rows.append(dict(series=ui.label(ind, meas), first=cv["first"], last=cv["last"], months=cv["n"], expected=cv["expected"], missing=", ".join(cv["missing"]) or "none"))
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    st.caption("Series months come from combining the 13-month tables in every bulletin. Months before the first bulletin's window are not available.")
with t3:
    diffs = cons[cons.differs_between_bulletins] if not cons.empty else cons
    st.write(f"{len(diffs)} series-months appear in several bulletins with different printed values.")
    if not diffs.empty:
        show = diffs[["indicator", "measure", "ref_month", "n_versions", "v_min", "v_max", "source_file"]].copy()
        show["spread"] = (show.v_max - show.v_min).round(2)
        st.dataframe(show.sort_values("spread", ascending=False), hide_index=True, width="stretch")
        st.caption("The most recent bulletin's value is used in analysis; every version is kept in the observations table.")
with t4:
    st.markdown("ESS prints Gregorian month names with Ethiopian year numbers (for example **September EFY2018**). "
                "Interpretation used here: the name marks the Ethiopian month that **begins** in that Gregorian month "
                "(Meskerem = September). This convention should be confirmed with ESS.")
    sample = []
    for y in (2017, 2018):
        for m in range(1, 13):
            p = make_period(y, m)
            sample.append(dict(printed=f"{p.ref_month[5:7]} / EFY{y}", ethiopian_month=p.ec_label, starts=p.start_date, ends=p.end_date, ref_month=p.ref_month))
    st.dataframe(pd.DataFrame(sample), hide_index=True, width="stretch")
with t5:
    st.write("Approve all values of one bulletin that have **no validation flags**. Flagged values stay unreviewed.")
    pick = st.selectbox("Bulletin", docs.file_name.tolist())
    flagged = flag_observations(eff[eff.source_file == pick], iss)
    todo = flagged[(flagged.n_flags == 0) & (flagged.review_status == "unreviewed")]
    st.write(f"{len(todo)} unreviewed, unflagged values; {int((flagged.n_flags > 0).sum())} flagged values will be skipped.")
    who = st.text_input("Reviewer name", value="intern", key="bulk")
    if st.button("Approve unflagged values", disabled=todo.empty):
        with ui.open_store() as s:
            for oid in todo.obs_id:
                s.add_review(oid, "approve", None, "bulk approval: no rule-based flags", who)
        st.success(f"Approved {len(todo)} values.")
