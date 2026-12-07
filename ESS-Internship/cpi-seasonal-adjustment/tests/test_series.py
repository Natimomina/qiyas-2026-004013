import numpy as np
import pandas as pd
import pytest

from cpi_sa.analysis.series import annual_inflation, coverage, monthly_inflation, seasonal_profile, seasonality_screen


def idx(vals, start="2020-01"):
    return pd.Series(vals, index=pd.period_range(start, periods=len(vals), freq="M"), dtype=float)


def test_monthly_inflation_formula():
    s = monthly_inflation(idx([100, 102, 101]))
    assert pd.isna(s.iloc[0]) and s.iloc[1] == pytest.approx(2.0) and s.iloc[2] == pytest.approx(-0.9803921568627451)


def test_annual_inflation_formula():
    v = [100] + [100] * 11 + [110, 121]
    a = annual_inflation(idx(v))
    assert a.iloc[12] == pytest.approx(10.0) and a.iloc[13] == pytest.approx(21.0)
    assert a.iloc[:12].isna().all()


def test_rates_rejected_as_levels():
    with pytest.raises(ValueError):
        monthly_inflation(idx([1.2, -0.5, 0.8]))


def test_coverage_detects_gaps():
    s = idx([1, 2, 3, 4, 5, 6])
    s = s.drop(s.index[2])
    c = coverage(s)
    assert c["n"] == 5 and c["expected"] == 6 and c["missing"] == ["2020-03"] and c["longest_run"] == 3
    assert coverage(idx([]))["n"] == 0


def test_seasonal_profile_counts():
    p = seasonal_profile(idx(list(range(30))))
    assert p["count"].sum() == 30 and p["count"].loc[1] == 3 and p["count"].loc[12] == 2


def test_screen_reports_low_power():
    rng = np.random.default_rng(0)
    r = seasonality_screen(idx(rng.normal(1, 0.3, 33)))
    assert r["min_obs_per_month"] == 2 and "low power" in r["caution"]
    assert 0 <= r["p_value"] <= 1
