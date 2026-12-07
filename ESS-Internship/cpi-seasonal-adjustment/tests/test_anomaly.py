import numpy as np
import pandas as pd

from cpi_sa.ml.anomaly import flag_anomalies, robust_z


def mk(vals):
    return pd.Series(vals, index=pd.period_range("2022-01", periods=len(vals), freq="M"), dtype=float)


def test_spike_is_flagged_not_declared_error():
    rng = np.random.default_rng(3)
    v = rng.normal(1.0, 0.2, 36)
    v[20] = 9.0
    a = flag_anomalies(mk(v))
    assert a.flag_robust_z.iloc[20] and a.flag_isolation_forest.iloc[20]
    assert a.flag_robust_z.sum() <= 3


def test_constant_series_has_no_flags():
    a = flag_anomalies(mk([1.0] * 24))
    assert not a.flag_robust_z.any()
    assert (robust_z(mk([2.0] * 10)) == 0).all()


def test_short_series_skips_isolation_forest():
    a = flag_anomalies(mk([1, 2, 1, 2, 1]))
    assert a.isolation_score.isna().all() and not a.flag_isolation_forest.any()
