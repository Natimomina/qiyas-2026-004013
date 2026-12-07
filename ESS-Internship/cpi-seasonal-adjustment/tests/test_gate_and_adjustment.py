import numpy as np
import pandas as pd
import pytest

from cpi_sa.adjustment.demo import TRUE_SEASONAL, make_demo_index
from cpi_sa.adjustment.gate import assess_series
from cpi_sa.adjustment.runner import run_adjustment
from cpi_sa.adjustment.x13 import X13NotAvailable, find_x13


def series(n, start="2020-01"):
    return pd.Series(np.linspace(100, 150, n), index=pd.period_range(start, periods=n, freq="M"))


def test_rates_are_never_adjustable():
    r = assess_series(series(120), "year-on-year rate")
    assert r.decision == "not_suitable" and "not an index level" in r.reasons[0]


def test_length_thresholds():
    assert assess_series(series(20), "index_level").decision == "not_suitable"
    assert assess_series(series(30), "index_level").decision == "exploratory_stl_only"
    assert assess_series(series(40), "index_level").decision == "eligible_x13"


def test_gap_breaks_series():
    s = series(60).drop(pd.Period("2022-06", "M"))
    r = assess_series(s, "index_level")
    assert "2022-06" in r.missing and r.longest_run < 60


def test_not_run_when_unsuitable_and_original_untouched():
    s = series(33)
    run = run_adjustment(s, "year-on-year rate", "x13", "test")
    assert run["status"] == "not_run" and run["results"] is None and "Not run" in run["message"]
    run = run_adjustment(s, "index_level", "x13", "test")
    assert run["status"] == "not_run" and "36" in run["message"]


def test_stl_recovers_known_seasonality():
    s = make_demo_index(96, noise=0.002)
    run = run_adjustment(s, "index_level", "stl", "demo", data_source="synthetic_demo")
    assert run["status"] == "completed" and "SYNTHETIC" in run["label"]
    res = run["results"]
    assert np.allclose(res.original, s.to_numpy())                     # original preserved
    est = res.groupby(pd.PeriodIndex(res.ref_month, freq="M").month).seasonal_factor.mean().to_numpy()
    assert np.corrcoef(est, np.exp(TRUE_SEASONAL))[0, 1] > 0.9


def _x13_available():
    try:
        find_x13()
        return True
    except X13NotAvailable:
        return False


@pytest.mark.skipif(not _x13_available(), reason="X-13 program not installed")
def test_x13_recovers_known_seasonality_and_reports_diagnostics():
    s = make_demo_index(96, noise=0.002)
    run = run_adjustment(s, "index_level", "x13", "demo", data_source="synthetic_demo")
    assert run["status"] == "completed", run["message"]
    res = run["results"]
    assert res.adjusted.notna().all() and np.allclose(res.original, s.to_numpy())
    est = res.groupby(pd.PeriodIndex(res.ref_month, freq="M").month).seasonal_factor.mean().to_numpy()
    assert np.corrcoef(est, np.exp(TRUE_SEASONAL))[0, 1] > 0.9
    d = run["diagnostics"]
    assert d["arima_model"] and len(d["M_statistics"]) == 11 and d["Q"] is not None
    # adjusted series has less month-to-month seasonal swing than the original
    assert res.adjusted.pct_change().std() < res.original.pct_change().std()
