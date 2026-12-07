"""Anomaly flags for monthly rates.

Two unsupervised methods are offered. Neither is trained on labelled ESS errors, so no accuracy,
precision or recall can be claimed. A flag means "unusual compared with the rest of this series" and
is NOT a confirmed data error.

* robust z-score: distance from the median in units of the median absolute deviation (MAD)
* Isolation Forest (scikit-learn): isolates points that are easy to separate from the rest
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


def robust_z(x: pd.Series) -> pd.Series:
    med = x.median()
    mad = (x - med).abs().median()
    if mad == 0:
        return pd.Series(0.0, index=x.index)
    return 0.6745 * (x - med) / mad


def flag_anomalies(rates: pd.Series, z_threshold: float = 3.5, contamination: float = 0.1, seed: int = 0) -> pd.DataFrame:
    s = rates.dropna()
    out = pd.DataFrame({"value": s, "robust_z": robust_z(s)})
    out["flag_robust_z"] = out.robust_z.abs() > z_threshold
    if len(s) >= 12:
        iso = IsolationForest(contamination=contamination, random_state=seed, n_estimators=200)
        X = np.c_[s.to_numpy(), s.diff().fillna(0).to_numpy()]
        iso.fit(X)
        out["isolation_score"] = -iso.score_samples(X)     # higher = more unusual
        out["flag_isolation_forest"] = iso.predict(X) == -1
    else:
        out["isolation_score"] = np.nan
        out["flag_isolation_forest"] = False
    out["flagged_by_both"] = out.flag_robust_z & out.flag_isolation_forest
    return out
