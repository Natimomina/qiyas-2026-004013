"""Data-quality checks for extracted ESS CPI observations.

Principles
----------
* A check can only FLAG a problem. It never changes a value.
* Severity: error = very likely wrong or unusable; warning = needs human review; info = context.
* A flag is not a confirmed data error: a value may be flagged and still be correct as printed.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from cpi_sa.utils.ethiopian_calendar import period_from_label

_MONTH_TOKEN = re.compile(r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*", re.I)

COLUMNS = ["check_id", "level", "severity", "source_file", "table_id", "ref_month",
           "indicator", "measure", "expected", "observed", "detail"]


def _issue(check_id, level, severity, detail, **kw) -> dict:
    row = {c: None for c in COLUMNS}
    row.update(check_id=check_id, level=level, severity=severity, detail=detail, **kw)
    return row


def month_from_filename(name: str) -> str | None:
    """Reporting month encoded in a file name such as '...-sept-efy-2018-final.pdf' (-> '2025-09')."""
    stem = re.sub(r"\.pdf$", "", name, flags=re.I)
    year = re.findall(r"(20\d{2})", stem)
    m = _MONTH_TOKEN.search(stem.replace("Inflation", "").replace("inflation", ""))
    if not year or not m:
        return None
    try:
        return period_from_label(m.group(1), int(year[-1])).ref_month
    except ValueError:
        return None


def validate_bulletin(obs: pd.DataFrame, meta: dict) -> list[dict]:
    """Checks that look at one bulletin on its own."""
    f = meta["file_name"]
    out: list[dict] = []
    ref = meta.get("bulletin_ref_month")
    fname_ref = month_from_filename(f)
    if fname_ref and ref and fname_ref != ref:
        out.append(_issue("filename_vs_content", "bulletin", "error",
                          f"File name suggests {fname_ref} but the tables end at {ref}",
                          source_file=f, expected=fname_ref, observed=ref))
    if meta.get("needs_ocr"):
        out.append(_issue("needs_ocr", "bulletin", "warning", "A page has almost no selectable text", source_file=f))

    monthly = obs[(obs.period_kind == "monthly") & (obs.table_id != "T2")]
    for t in ["T1", "T3", "T4", "T5"]:
        d = monthly[monthly.table_id == t]
        if d.empty:
            out.append(_issue("table_missing", "bulletin", "error", f"{t} produced no observations", source_file=f, table_id=t))
            continue
        last = d.ref_month.max()
        if ref and last != ref:
            out.append(_issue("table_last_month", "bulletin", "error", f"{t} ends at {last}, bulletin month is {ref}",
                              source_file=f, table_id=t, expected=ref, observed=last))
        n = d[["indicator", "measure"]].drop_duplicates().iloc[0]
        n_rows = d[(d.indicator == n.indicator) & (d.measure == n.measure)].shape[0]
        if n_rows not in (13, 14):
            out.append(_issue("row_count", "bulletin", "warning", f"{t} has {n_rows} monthly rows (expected 13)",
                              source_file=f, table_id=t, expected=13, observed=n_rows))

    # narrative text versus tables
    def val(table, ind, meas, month=None, item=None):
        d = obs[(obs.table_id == table) & (obs.indicator == ind) & (obs.measure == meas)]
        if item:
            d = d[d["item"] == item]
        if month:
            d = d[d.ref_month == month]
        return None if d.empty else float(d.sort_values("row_order").iloc[-1].value)

    claims = [("text_general_yoy", val("T1", "general", "yoy_inflation_pct", ref), "T1"),
              ("text_general_mom", val("T3", "general", "mom_inflation_pct", ref), "T3"),
              ("text_food_total_yoy", val("T2", "component", "yoy_inflation_pct", item="food_total"), "T2")]
    for key, table_val, tid in claims:
        txt = meta.get(key)
        if txt is None or (isinstance(txt, float) and np.isnan(txt)) or table_val is None:
            out.append(_issue("text_claim_not_found", "bulletin", "info", f"{key} could not be read from the text",
                              source_file=f, table_id=tid))
        elif abs(txt - table_val) > 0.051:
            out.append(_issue("text_vs_table", "bulletin", "warning",
                              f"Narrative says {txt} but table gives {table_val} ({key})",
                              source_file=f, table_id=tid, ref_month=ref, expected=txt, observed=table_val))

    # moving-average identity: MA inflation(last) = MA index(last) / MA index(12 months earlier) - 1
    idx = monthly[(monthly.measure == "ma12_cpi_index")].sort_values("ref_month")
    inf = monthly[(monthly.indicator == "general") & (monthly.measure == "ma12_inflation_pct")].sort_values("ref_month")
    if len(idx) >= 13 and not inf.empty:
        implied = (idx.value.iloc[-1] / idx.value.iloc[-13] - 1) * 100
        if abs(implied - inf.value.iloc[-1]) > 0.15:
            out.append(_issue("ma_identity", "bulletin", "warning",
                              f"MA inflation {inf.value.iloc[-1]} vs {implied:.2f} implied by the MA index",
                              source_file=f, table_id="T4", ref_month=ref, expected=round(implied, 2), observed=inf.value.iloc[-1]))

    # weights
    w = obs[(obs.measure == "weight_pct") & (obs["item"].isin(["food_total", "nonfood_total"]))]
    if len(w) == 2 and abs(w.value.sum() - 100) > 0.15:
        out.append(_issue("weights_sum", "bulletin", "warning", f"Food + non-food weights sum to {w.value.sum():.1f}",
                          source_file=f, table_id="T2", expected=100, observed=w.value.sum()))

    # year-on-year general vs weighted food / non-food (indicative; weights drift over time)
    wf = w[w["item"] == "food_total"].value
    if len(wf) == 1:
        wf = float(wf.iloc[0]) / 100
        piv = monthly[(monthly.table_id == "T1") & (monthly.measure == "yoy_inflation_pct")].pivot_table(
            index="ref_month", columns="indicator", values="value")
        if {"general", "food", "non_food"} <= set(piv.columns):
            gap = (piv.general - (wf * piv.food + (1 - wf) * piv.non_food)).abs()
            bad = gap[gap > 0.8]
            for m, g in bad.items():
                out.append(_issue("yoy_weighted_gap", "bulletin", "warning",
                                  f"General YoY differs from weighted food/non-food by {g:.2f} points (indicative check)",
                                  source_file=f, table_id="T1", ref_month=m, observed=round(float(g), 2)))

    # plausible ranges
    rng = {"yoy_inflation_pct": (-30, 150), "mom_inflation_pct": (-15, 30), "weight_pct": (0, 100),
           "ma12_inflation_pct": (-30, 150), "ma12_cpi_index": (50, 5000)}
    for meas, (lo, hi) in rng.items():
        d = obs[(obs.measure == meas) & ((obs.value < lo) | (obs.value > hi))]
        for _, r in d.iterrows():
            out.append(_issue("range", "bulletin", "warning", f"{meas}={r.value} outside {lo}..{hi}",
                              source_file=f, table_id=r.table_id, ref_month=r.ref_month, indicator=r.indicator, measure=meas, observed=r.value))
    return out


def validate_collection(obs: pd.DataFrame, metas: list[dict]) -> list[dict]:
    """Checks that compare bulletins with each other."""
    out: list[dict] = []
    m = pd.DataFrame(metas)
    # duplicates
    for col, cid in [("sha256", "duplicate_file"), ("bulletin_ref_month", "duplicate_reporting_month")]:
        dup = m[m.duplicated(col, keep=False)]
        for key, g in dup.groupby(col):
            out.append(_issue(cid, "collection", "error", f"Same {col} in: {', '.join(g.file_name)}"))
    # missing bulletin months
    months = sorted(m.bulletin_ref_month.dropna().unique())
    if months:
        full = pd.period_range(months[0], months[-1], freq="M").astype(str)
        for gap in sorted(set(full) - set(months)):
            out.append(_issue("missing_bulletin_month", "collection", "warning", f"No bulletin supplied for {gap}", ref_month=gap))
    # same observation printed in several bulletins
    mon = obs[(obs.period_kind == "monthly") & (obs.table_id != "T2")]
    g = mon.groupby(["indicator", "measure", "ref_month"])
    for (ind, meas, rm), d in g:
        if d.value.nunique() > 1 and (d.value.max() - d.value.min()) > 0.0001:
            lo, hi = d.value.min(), d.value.max()
            files = "; ".join(f"{r.bulletin_ref_month}:{r.value}" for r in d.sort_values("bulletin_ref_month").itertuples())
            out.append(_issue("vintage_difference", "collection", "warning",
                              f"{ind}/{meas} for {rm} differs between bulletins ({files})",
                              ref_month=rm, indicator=ind, measure=meas, expected=lo, observed=hi))
    return out


def cross_table_identity(series: pd.DataFrame, tol: float = 0.6) -> list[dict]:
    """Year-on-year change must be consistent with month-on-month rates.

    (1 + yoy_t) / (1 + yoy_{t-1}) = (1 + mom_t) / (1 + mom_{t-12})   for the general index.
    Differences larger than rounding (0.1 printed decimals) point to an inconsistent pair of published values.
    `series` is a long table with columns indicator, measure, ref_month, value (one value per month).
    """
    g = series[series.indicator == "general"]
    yoy = g[g.measure == "yoy_inflation_pct"].set_index("ref_month").value
    mom = g[g.measure == "mom_inflation_pct"].set_index("ref_month").value
    out = []
    for t in yoy.index:
        p = pd.Period(t, "M")
        t1, t12 = str(p - 1), str(p - 12)
        if t1 in yoy.index and t in mom.index and t12 in mom.index:
            lhs = ((1 + yoy[t] / 100) / (1 + yoy[t1] / 100) - 1) * 100
            rhs = ((1 + mom[t] / 100) / (1 + mom[t12] / 100) - 1) * 100
            if abs(rhs - lhs) > tol:
                out.append(_issue("yoy_mom_identity", "series", "warning",
                                  f"Published YoY and MoM rates disagree by {rhs - lhs:+.2f} points around {t} "
                                  f"(involves MoM of {t} and {t12} and YoY of {t} and {t1}); cannot tell which value is wrong",
                                  ref_month=t, indicator="general", measure="yoy/mom", expected=round(lhs, 2), observed=round(rhs, 2)))
    return out


def flag_observations(obs: pd.DataFrame, issues: pd.DataFrame) -> pd.DataFrame:
    """Add n_flags / flag_detail to observations that appear in at least one validation issue.

    Matching is by (source file, table, month) for bulletin-level issues and by
    (indicator, measure, month) for cross-bulletin and cross-table issues. This is a RULE-BASED status,
    not a statistical confidence score and not a trained model.
    """
    out = obs.copy()
    out["n_flags"] = 0
    out["flag_detail"] = ""
    if issues.empty:
        return out
    for r in issues[issues.severity.isin(["warning", "error"])].itertuples():
        mask = pd.Series(False, index=out.index)
        if r.source_file and r.table_id and r.ref_month:
            mask = (out.source_file == r.source_file) & (out.table_id == r.table_id) & (out.ref_month == r.ref_month)
        elif r.source_file and r.table_id:
            mask = (out.source_file == r.source_file) & (out.table_id == r.table_id)
        elif r.indicator and r.ref_month and r.measure in set(out.measure):
            mask = (out.indicator == r.indicator) & (out.measure == r.measure) & (out.ref_month == r.ref_month)
        elif r.indicator and r.ref_month and r.measure == "yoy/mom":
            mask = (out.indicator == r.indicator) & (out.ref_month == r.ref_month) & out.measure.isin(["yoy_inflation_pct", "mom_inflation_pct"])
        out.loc[mask, "n_flags"] += 1
        out.loc[mask, "flag_detail"] += r.check_id + "; "
    return out
