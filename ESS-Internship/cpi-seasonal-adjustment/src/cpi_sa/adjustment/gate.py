"""Suitability gate: decides what a series can honestly support BEFORE any adjustment is run.

Rules (all configurable in config/settings.toml and documented in docs/seasonal_adjustment_methodology.md):
* The series must be an INDEX LEVEL. Inflation rates (year-on-year, month-on-month) and moving
  averages are already transformed and must not be seasonally adjusted as if they were levels.
* X-13ARIMA-SEATS needs at least `x13_min_observations` (default 36) consecutive monthly values.
* STL (exploratory) needs at least `stl_min_observations` (default 24).
* Gaps break the series; the longest unbroken run is what counts.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

import pandas as pd

from cpi_sa.analysis.series import coverage
from cpi_sa.utils.config import load_settings

LEVEL_KINDS = {"index_level"}


@dataclass
class Suitability:
    series_key: str
    kind: str
    n_obs: int
    longest_run: int
    first: str | None
    last: str | None
    missing: list = field(default_factory=list)
    x13_allowed: bool = False
    stl_allowed: bool = False
    decision: str = "not_suitable"          # eligible_x13 | exploratory_stl_only | not_suitable
    reasons: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    obs_per_calendar_month: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return asdict(self)


def assess_series(s: pd.Series, kind: str, series_key: str = "", known_inconsistencies: int = 0) -> Suitability:
    cfg = load_settings()["adjustment"]
    cov = coverage(s)
    per_month = s.dropna().groupby([p.month for p in s.dropna().index]).size().reindex(range(1, 13), fill_value=0).to_dict()
    r = Suitability(series_key, kind, cov["n"], cov["longest_run"], cov["first"], cov["last"], cov["missing"],
                    obs_per_calendar_month=per_month)
    if kind not in LEVEL_KINDS:
        r.reasons.append(f"The series is of type '{kind}', not an index level. Seasonal adjustment of rates or "
                         "moving averages is not statistically meaningful; an index-level series is required.")
        r.decision = "not_suitable"
        return r
    n = cov["longest_run"]
    r.x13_allowed = n >= cfg["x13_min_observations"]
    r.stl_allowed = n >= cfg["stl_min_observations"]
    if not r.x13_allowed:
        r.reasons.append(f"Only {n} consecutive monthly observations; X-13ARIMA-SEATS needs at least "
                         f"{cfg['x13_min_observations']} (and {cfg['recommended_observations']} or more for stable factors).")
    if not r.stl_allowed:
        r.reasons.append(f"Only {n} consecutive observations; even exploratory STL needs {cfg['stl_min_observations']}.")
    if cov["missing"]:
        r.warnings.append(f"Missing months break the series: {', '.join(cov['missing'][:6])}")
    if min(per_month.values()) < 3:
        r.warnings.append("Some calendar months have fewer than 3 observations, so seasonal factors for those months are weakly determined.")
    if n < cfg["recommended_observations"] and r.x13_allowed:
        r.warnings.append(f"Fewer than {cfg['recommended_observations']} observations: factors may be unstable.")
    if known_inconsistencies:
        r.warnings.append(f"{known_inconsistencies} published values in this series are inconsistent with each other; resolve before adjusting.")
    r.decision = "eligible_x13" if r.x13_allowed else ("exploratory_stl_only" if r.stl_allowed else "not_suitable")
    return r
