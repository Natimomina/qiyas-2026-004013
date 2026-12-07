"""STL decomposition (exploratory only, multiplicative via logs)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from statsmodels.tsa.seasonal import STL


def run_stl(s: pd.Series, robust: bool = True) -> tuple[pd.DataFrame, dict]:
    """Decompose log(series) into trend + seasonal + remainder.

    Returns a table (original, adjusted, seasonal_factor, trend, irregular) and diagnostics.
    Seasonal/trend strength follow Wang, Smith & Hyndman (2006): values near 0 mean weak, near 1 strong.
    """
    if (s <= 0).any():
        raise ValueError("STL on logs needs positive index levels")
    y = np.log(s.to_numpy(float))
    ts = pd.Series(y, index=s.index.to_timestamp(how="start"))
    res = STL(ts, period=12, robust=robust).fit()
    seas, trend, rem = res.seasonal.to_numpy(), res.trend.to_numpy(), res.resid.to_numpy()
    factor = np.exp(seas)
    out = pd.DataFrame({"ref_month": [str(p) for p in s.index], "original": s.to_numpy(float),
                        "adjusted": s.to_numpy(float) / factor, "seasonal_factor": factor,
                        "trend": np.exp(trend), "irregular": np.exp(rem)})
    fs = max(0.0, 1 - np.var(rem) / np.var(seas + rem))
    ft = max(0.0, 1 - np.var(rem) / np.var(trend + rem))
    diag = dict(method="STL (exploratory)", seasonal_strength=round(float(fs), 3), trend_strength=round(float(ft), 3),
                seasonal_factor_min=round(float(factor.min()), 4), seasonal_factor_max=round(float(factor.max()), 4),
                note="STL is an exploratory decomposition, not an approved seasonal-adjustment method.")
    return out, diag
