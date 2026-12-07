import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from components import ui  # noqa: E402
from cpi_sa.adjustment.demo import DEMO_LABEL, TRUE_SEASONAL, make_demo_index  # noqa: E402
from cpi_sa.adjustment.gate import assess_series  # noqa: E402
from cpi_sa.adjustment.runner import run_adjustment  # noqa: E402
from cpi_sa.analysis.series import candidate_series, series_kind, seasonality_screen, to_monthly_series  # noqa: E402

ui.setup("Seasonal adjustment", "Suitability checks first. A method is run only when the series can support it.")
d = ui.load_all()
cons = d["cons"]
n_inc = int((d["issues"].check_id == "yoy_mom_identity").sum()) if not d["issues"].empty else 0

t1, t2, t3, t4 = st.tabs(["Suitability of ESS series", "Seasonality screening", "Run adjustment", "Method demonstration (synthetic data)"])

with t1:
    if cons.empty:
        ui.empty_state("No data yet", "Process bulletins first.")
    else:
        rows, suits = [], []
        for ind, meas in candidate_series(cons):
            s = to_monthly_series(cons, ind, meas)
            r = assess_series(s, series_kind(meas), ui.label(ind, meas), n_inc if meas in ("yoy_inflation_pct", "mom_inflation_pct") else 0)
            suits.append(r)
            rows.append({"Series": r.series_key, "Type": r.kind, "Months": r.n_obs, "Longest run": r.longest_run,
                         "Decision": {"eligible_x13": "Eligible", "exploratory_stl_only": "Exploratory only", "not_suitable": "Not suitable"}[r.decision],
                         "Main reason": (r.reasons or r.warnings or ["-"])[0]})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        if not any(r.decision == "eligible_x13" for r in suits):
            ui.banner("bad", "<b>No series from the supplied bulletins can be seasonally adjusted.</b> The honest result is shown here instead of "
                             "a manufactured adjustment.")
        st.markdown("""
**Why**
- The bulletins print **year-on-year and month-on-month rates** and a **12-month moving-average index**. Seasonal adjustment needs the monthly **index level**. Rates are already
  differences, and a 12-month moving average has had its yearly pattern removed by construction.
- The combined bulletins span only **33 months** (September 2023 to May 2026). X-13ARIMA-SEATS needs at least 36, and 60 or more for stable factors.
- ESS's own published month-on-month and year-on-year rates disagree with each other for two months (see Validation), so even a chain-linked index built from month-on-month rates would be unreliable.

**What would make it possible**
- Earlier ESS bulletins that print monthly CPI index levels (the older layout, base December 2016 = 100), giving at least 36 and ideally 60+ consecutive months.
- ESS confirmation of which published value is correct where bulletins disagree, and of the treatment of the rebasing planned for September 2025.
""")
with t2:
    if cons.empty:
        ui.empty_state("No data yet", "Process bulletins first.")
    else:
        mom = to_monthly_series(cons, "general", "mom_inflation_pct")
        sc = seasonality_screen(mom)
        p = sc["p_value"]
        a, b, c = st.columns(3)
        a.metric("Observations", len(mom))
        b.metric("Per calendar month", f"{sc['min_obs_per_month']} to {sc['max_obs_per_month']}")
        c.metric("Kruskal-Wallis p-value", "n/a" if p is None else f"{p:.3f}")
        ui.banner("warn", "This is a screening tool for the published month-on-month rates, not a seasonal adjustment. " + sc["caution"] +
                          " A p-value near or above 0.05 is neither proof of seasonality nor proof of its absence.")
        prof = sc["profile"].copy()
        prof.index = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        st.dataframe(prof.round(2), width="stretch")
with t3:
    ui.banner("info", "Pick a series and a method. The run proceeds only if the suitability rules pass; otherwise the reason is shown and the original series is displayed unchanged.")
    pairs = candidate_series(cons) if not cons.empty else []
    if not pairs:
        ui.empty_state("No series available", "Process bulletins first.")
    else:
        names = {ui.label(i, m): (i, m) for i, m in pairs}
        choice = st.selectbox("Series", list(names))
        method = st.radio("Method", ["x13", "stl"], format_func=lambda m: "X-13ARIMA-SEATS (candidate method)" if m == "x13" else "STL (exploratory)", horizontal=True)
        ind, meas = names[choice]
        s = to_monthly_series(cons, ind, meas)
        if st.button("Check and run", type="primary"):
            run = run_adjustment(s, series_kind(meas), method, choice, "ess", known_inconsistencies=n_inc if "inflation" in meas else 0)
            if run["status"] == "completed":
                st.success(run["message"])
            else:
                ui.banner("bad", run["message"])
            fig = go.Figure(go.Scatter(x=[p.to_timestamp() for p in s.index], y=s.values, name="Original (as published)", mode="lines+markers"))
            st.plotly_chart(ui.plotly_layout(fig), width="stretch")
            st.caption("No adjusted series is shown because none was produced.")
with t4:
    ui.banner("synthetic", DEMO_LABEL + ". Generated here only to show that the methods work when a series is long enough.")
    c1, c2, c3 = st.columns(3)
    n = c1.slider("Months", 36, 144, 96, step=12)
    noise = c2.slider("Random noise", 0.001, 0.02, 0.004, step=0.001, format="%.3f")
    method = c3.radio("Method", ["x13", "stl"], format_func=lambda m: "X-13ARIMA-SEATS" if m == "x13" else "STL (exploratory)", horizontal=True, key="m_demo")
    syn = make_demo_index(n, noise=noise)
    run = run_adjustment(syn, "index_level", method, "synthetic demo index", data_source="synthetic_demo")
    if run["status"] != "completed":
        ui.banner("bad", run["message"])
    else:
        res = run["results"]
        fig = go.Figure()
        x = pd.PeriodIndex(res.ref_month, freq="M").to_timestamp()
        fig.add_trace(go.Scatter(x=x, y=res.original, name="Original (synthetic)", line=dict(color="#7A8B99")))
        fig.add_trace(go.Scatter(x=x, y=res.adjusted, name="Seasonally adjusted", line=dict(color="#0F766E", width=2.6)))
        fig.add_trace(go.Scatter(x=x, y=res.trend, name="Trend", line=dict(color="#B7791F", dash="dot")))
        st.plotly_chart(ui.plotly_layout(fig, 400), width="stretch")
        res = res.assign(month=pd.PeriodIndex(res.ref_month, freq="M").month)
        est = res.groupby("month").seasonal_factor.mean()
        true = np.exp(TRUE_SEASONAL)
        fig2 = go.Figure()
        mnames = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        fig2.add_trace(go.Bar(x=mnames, y=est.values, name="Estimated factor", marker_color="#0F766E"))
        fig2.add_trace(go.Scatter(x=mnames, y=true, name="True factor used to build the data", mode="markers", marker=dict(size=10, color="#C0392B", symbol="diamond")))
        fig2.update_yaxes(range=[0.96, 1.04])
        st.plotly_chart(ui.plotly_layout(fig2, 320), width="stretch")
        corr = float(np.corrcoef(est.values, true)[0, 1])
        st.caption(f"Correlation between estimated and true factors: {corr:.3f}. This is possible only because the synthetic data were built with a known pattern.")
        diag = run["diagnostics"]
        st.subheader("Diagnostics")
        if method == "x13":
            ms = diag.get("M_statistics", {})
            st.write(f"Model: `{diag.get('arima_model')}` | Q: {diag.get('Q')} | Stable-seasonality F: {diag.get('stable_seasonality_F')}")
            st.dataframe(pd.DataFrame({"statistic": list(ms), "value": [float(v) if v is not None else float("nan") for v in ms.values()]}), hide_index=True, width="stretch")
            st.caption("M and Q statistics below 1 are conventionally read as acceptable quality; they are guidance, not an ESS standard.")
        else:
            st.write({k: v for k, v in diag.items() if k != "note"})
        st.download_button("Download this synthetic comparison (CSV)", run["results"].to_csv(index=False).encode(), "SYNTHETIC_demo_adjustment.csv", "text/csv")
