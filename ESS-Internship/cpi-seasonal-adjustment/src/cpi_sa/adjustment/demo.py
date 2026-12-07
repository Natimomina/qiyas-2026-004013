"""Synthetic demonstration series.

THIS IS NOT ESS DATA. It exists only to show that the adjustment modules work end-to-end when a series is
long enough. Values are generated from a known trend, a known seasonal pattern and random noise, so the
true seasonal pattern is known. Always label results derived from it as SYNTHETIC DEMONSTRATION.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

DEMO_LABEL = "SYNTHETIC DEMONSTRATION DATA: not ESS statistics"
TRUE_SEASONAL = np.array([-0.012, -0.010, 0.000, 0.006, 0.010, 0.012, 0.014, 0.012, 0.008, -0.002, -0.014, -0.024])


def make_demo_index(n_months: int = 96, start: str = "2015-01", seed: int = 42, growth: float = 0.008, noise: float = 0.004) -> pd.Series:
    rng = np.random.default_rng(seed)
    idx = pd.period_range(start, periods=n_months, freq="M")
    t = np.arange(n_months)
    seas = np.array([TRUE_SEASONAL[p.month - 1] for p in idx])
    y = 100 * np.exp(growth * t + seas + rng.normal(0, noise, n_months))
    return pd.Series(y, index=idx, name="synthetic_demo_index")
