"""Run a seasonal adjustment only if the suitability gate allows it, and label the outcome honestly."""
from __future__ import annotations

import uuid

import pandas as pd

from cpi_sa.adjustment.gate import Suitability, assess_series
from cpi_sa.adjustment.stl_adjust import run_stl
from cpi_sa.adjustment.x13 import X13NotAvailable, run_x13

LABELS = {
    "ess": "EXPERIMENTAL: not an official ESS statistic. Method suitability must be reviewed by the ESS statistical supervisor.",
    "synthetic_demo": "SYNTHETIC DEMONSTRATION DATA: not ESS statistics.",
}


def run_adjustment(series: pd.Series, kind: str, method: str, series_key: str, data_source: str = "ess",
                   settings: dict | None = None, known_inconsistencies: int = 0) -> dict:
    """Return a dict with status, suitability, results (DataFrame or None) and diagnostics.

    status is one of: completed, not_run (gate refused), failed (the program raised an error).
    The original series is never modified; results hold original and adjusted values side by side.
    """
    suit = assess_series(series, kind, series_key, known_inconsistencies)
    run = dict(run_id=uuid.uuid4().hex[:12], series_key=series_key, data_source=data_source, method=method,
               settings=settings or {}, suitability=suit.as_dict(), diagnostics={}, results=None,
               label=LABELS.get(data_source, LABELS["ess"]))
    allowed = suit.x13_allowed if method == "x13" else suit.stl_allowed
    if kind != "index_level" or not allowed:
        run["status"] = "not_run"
        run["message"] = "Not run: " + " ".join(suit.reasons or ["the series is not suitable for this method."])
        return run
    try:
        use = series.dropna()
        if method == "x13":
            res, diag = run_x13(use, settings)
        elif method == "stl":
            res, diag = run_stl(use)
        else:
            raise ValueError(f"unknown method {method}")
        if res["adjusted"].isna().any():
            raise RuntimeError("adjusted series contains missing values")
        run.update(status="completed", results=res, diagnostics=diag, message="Completed. Review the diagnostics before using the results.")
    except X13NotAvailable as exc:
        run.update(status="failed", message=str(exc))
    except Exception as exc:  # noqa: BLE001
        run.update(status="failed", message=f"{type(exc).__name__}: {exc}")
    return run
