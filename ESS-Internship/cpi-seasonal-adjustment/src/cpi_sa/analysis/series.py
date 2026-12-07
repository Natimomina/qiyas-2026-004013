"""CPI time-series helpers: inflation formulas, coverage and seasonality screening."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def to_monthly_series(df: pd.DataFrame, indicator: str, measure: str, value_col: str = "value") -> pd.Series:
    """Select one series from a consolidated table and index it by monthly Period."""
    d = df[(df.indicator == indicator) & (df.measure == measure)].sort_values("ref_month")
    return pd.Series(d[value_col].to_numpy(float), index=pd.PeriodIndex(d.ref_month, freq="M"), name=f"{indicator}:{measure}")


def monthly_inflation(index: pd.Series) -> pd.Series:
    """Monthly inflation (%) = ((CPI_t / CPI_{t-1}) - 1) * 100. Needs INDEX LEVELS, not rates."""
    _require_levels(index)
    return (index / index.shift(1) - 1) * 100


def annual_inflation(index: pd.Series) -> pd.Series:
    """Year-over-year inflation (%) = ((CPI_t / CPI_{t-12}) - 1) * 100."""
    _require_levels(index)
    return (index / index.shift(12) - 1) * 100


def _require_levels(s: pd.Series):
    if (s <= 0).any():
        raise ValueError("Index levels must be positive. Do not pass inflation rates to this function.")


def coverage(s: pd.Series) -> dict:
    """First/last month, number of observations, missing months and the longest unbroken run."""
    s = s.dropna()
    if s.empty:
        return dict(n=0, first=None, last=None, expected=0, missing=[], longest_run=0)
    full = pd.period_range(s.index.min(), s.index.max(), freq="M")
    missing = [str(p) for p in full.difference(s.index)]
    run = best = 0
    for p in full:
        run = run + 1 if p in s.index else 0
        best = max(best, run)
    return dict(n=int(len(s)), first=str(s.index.min()), last=str(s.index.max()), expected=len(full),
                missing=missing, longest_run=best)


def seasonal_profile(rates: pd.Series) -> pd.DataFrame:
    """Average of a monthly rate by calendar month, with the number of observations behind each average."""
    d = pd.DataFrame({"rate": rates.dropna().to_numpy(), "month": [p.month for p in rates.dropna().index]})
    g = d.groupby("month").rate.agg(["count", "mean", "median", "min", "max"]).reindex(range(1, 13))
    g["count"] = g["count"].fillna(0).astype(int)
    return g


def seasonality_screen(rates: pd.Series) -> dict:
    """Exploratory test for a calendar-month pattern in a monthly rate (Kruskal-Wallis).

    This is a SCREENING tool for short series. It cannot replace the diagnostics of a seasonal
    adjustment program, and with only 2-3 observations per month its power is low: a large p-value
    means "no evidence found", not "no seasonality".
    """
    prof = seasonal_profile(rates)
    groups = [g.rate.to_numpy() for _, g in
              pd.DataFrame({"rate": rates.dropna().to_numpy(), "m": [p.month for p in rates.dropna().index]}).groupby("m") if len(g) >= 2]
    out = dict(profile=prof, min_obs_per_month=int(prof["count"].min()), max_obs_per_month=int(prof["count"].max()),
               n_months_with_data=int((prof["count"] > 0).sum()), groups_tested=len(groups))
    if len(groups) >= 3 and sum(len(g) for g in groups) > len(groups):
        h, p = stats.kruskal(*groups)
        out.update(kruskal_h=float(h), p_value=float(p))
    else:
        out.update(kruskal_h=None, p_value=None)
    out["caution"] = ("Each calendar month is observed only %d-%d times, so the test has very low power "
                      "and the pattern cannot be separated from the trend." % (out["min_obs_per_month"], out["max_obs_per_month"]))
    return out


# What kind of quantity each published measure is. Only "index_level" can be seasonally adjusted.
SERIES_KINDS = {
    "yoy_inflation_pct": "year-on-year rate",
    "mom_inflation_pct": "month-on-month rate",
    "ma12_inflation_pct": "moving-average rate",
    "ma12_cpi_index": "12-month moving-average index",
    "index_level": "index_level",
}


def series_kind(measure: str) -> str:
    return SERIES_KINDS.get(measure, "other")


def candidate_series(cons: pd.DataFrame) -> list[tuple[str, str]]:
    """All (indicator, measure) pairs available as monthly series in the consolidated table."""
    if cons.empty:
        return []
    return sorted({(r.indicator, r.measure) for r in cons[["indicator", "measure"]].drop_duplicates().itertuples()})
