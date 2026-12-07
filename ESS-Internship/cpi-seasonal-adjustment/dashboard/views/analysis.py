import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from components import ui  # noqa: E402
from cpi_sa.analysis.series import candidate_series, coverage, seasonal_profile, to_monthly_series  # noqa: E402
from cpi_sa.ml.anomaly import flag_anomalies  # noqa: E402

ui.setup("CPI analysis", "Explore the indicators that are actually published in the supplied bulletins.")
d = ui.load_all()
cons, eff = d["cons"], d["eff"]
if cons.empty:
    ui.empty_state("No data yet", "Process bulletins on the <b>Documents</b> page first.")
    st.stop()

t1, t2, t3, t4 = st.tabs(["Indicator explorer", "Expenditure groups", "Calendar-month pattern and anomalies", "Definitions"])
with t1:
    cands = candidate_series(cons)
    opts = {ui.label(i, m): (i, m) for i, m in cands}
    picks = st.multiselect("Series", list(opts), default=[k for k in opts if "Year-on-year" in k])
    months = sorted(cons.ref_month.unique())
    lo, hi = st.select_slider("Period", options=months, value=(months[0], months[-1]))
    if not picks:
        ui.empty_state("Choose at least one series", "Select indicators above.")
    else:
        measures = {opts[p][1] for p in picks}
        if len(measures) > 1:
            ui.banner("warn", "You selected series with different units (for example rates and index levels). They are drawn on the same axis only for convenience; do not compare their sizes.")
        fig = go.Figure()
        rows = []
        for p in picks:
            ind, meas = opts[p]
            s = to_monthly_series(cons, ind, meas)
            s = s[(s.index >= pd.Period(lo, "M")) & (s.index <= pd.Period(hi, "M"))]
            fig.add_trace(go.Scatter(x=[x.to_timestamp() for x in s.index], y=s.values, name=p, mode="lines+markers", line=dict(width=2.4), marker=dict(size=5)))
            rows.append(s.rename(p))
        st.plotly_chart(ui.plotly_layout(fig, 420), width="stretch")
        tbl = pd.concat(rows, axis=1)
        tbl.index = tbl.index.astype(str)
        st.dataframe(tbl, width="stretch")
        base = cons[cons.differs_between_bulletins]
        if not base.empty:
            st.caption(f"{len(base)} series-months differ between bulletins; the most recent bulletin's value is shown. See Validation.")
    st.caption("Regional CPI, and index levels for expenditure groups, are not printed in these bulletins, so they cannot be shown.")
with t2:
    comp = eff[(eff.table_id == "T2") & (eff.review_status != "reject")].copy()
    comp["Group"] = comp["item"].map(ui.ITEM_LABELS)
    meas = st.radio("Measure", ["yoy_inflation_pct", "mom_inflation_pct", "weight_pct"], format_func=lambda m: ui.MEASURE_LABELS[m], horizontal=True)
    chosen = st.multiselect("Groups", sorted(comp.Group.unique()), default=["Food and non-alcoholic beverages", "Non-food (total)", "Meat", "Bread and cereals"])
    c = comp[(comp.measure == meas) & comp.Group.isin(chosen)].sort_values("ref_month")
    if c.empty:
        ui.empty_state("Nothing selected", "Choose at least one group.")
    else:
        fig = px.line(c, x="ref_month", y="effective_value", color="Group", markers=True)
        fig.update_layout(xaxis_title="Bulletin month", yaxis_title=ui.MEASURE_LABELS[meas])
        st.plotly_chart(ui.plotly_layout(fig, 420), width="stretch")
    st.caption("Table 2 of each bulletin gives one value per group for that bulletin's month, so these series have one point per bulletin.")
with t3:
    mom = to_monthly_series(cons, "general", "mom_inflation_pct")
    prof = seasonal_profile(mom)
    cnt = prof["count"]
    fig = go.Figure(go.Bar(x=["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], y=prof["mean"], marker_color="#0F766E",
                           text=[f"n={n}" for n in cnt], textposition="outside", name="Average monthly inflation"))
    fig.update_layout(title="Average month-on-month inflation by Gregorian month name (printed in the bulletins)", yaxis_title="%")
    st.plotly_chart(ui.plotly_layout(fig, 360), width="stretch")
    ui.banner("warn", "Each month is based on only 2 to 3 observations and the series contains trend and shocks, so this is a <b>screening view</b>, "
                      "not seasonal factors. See Seasonal adjustment.")
    a = flag_anomalies(mom)
    st.subheader("Unusual monthly changes")
    st.write("Flags from two unsupervised methods (robust z-score and Isolation Forest). They mean 'unusual compared with the rest of this series', "
             "not 'wrong'. No model was trained on labelled errors, so no accuracy figure applies.")
    hit = a[a.flag_robust_z | a.flag_isolation_forest].copy()
    hit.index = hit.index.astype(str)
    if hit.empty:
        st.success("No monthly changes were flagged.")
    else:
        st.dataframe(hit.round(2), width="stretch")
with t4:
    st.markdown("""
**Monthly inflation (%)** = ((CPI this month / CPI previous month) - 1) x 100
**Annual (year-on-year) inflation (%)** = ((CPI this month / CPI same month a year earlier) - 1) x 100
**12-month moving average** = average of the last 12 monthly values (removes yearly seasonality by construction)

ESS prints the **rates** (not the index levels) in the supplied bulletins. These formulas are therefore implemented and tested
for use when index levels are available, but they cannot be recomputed from the current bulletins. The rates shown here are exactly as published.
Index levels and rates are different quantities: never mix them in one calculation.
""")
