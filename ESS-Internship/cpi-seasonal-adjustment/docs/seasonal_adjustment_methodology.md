# Seasonal adjustment methodology

## What the data can support

| Requirement | Supplied bulletins | Verdict |
|---|---|---|
| A monthly **index-level** series | Not printed. Tables give year-on-year and month-on-month **rates** and a 12-month **moving-average** index. | **Not met** |
| At least 36 consecutive months for X-13ARIMA-SEATS (60+ preferred) | 33 months (September 2023 to May 2026) | **Not met** |
| Consistent published values | Year-on-year and month-on-month rates contradict each other in two months; 14 series-months differ between bulletins | Needs ESS clarification |
| Stable conditions | Year-on-year inflation fell from 29.4% (January 2024) to 9.4% (March 2026) and rose again; likely structural changes | Needs outlier/level-shift treatment |

Why rates and moving averages cannot be adjusted: a year-on-year rate compares a month with the same month last year, which already removes a stable seasonal pattern; a 12-month moving average removes any pattern that repeats yearly by construction.
Adjusting them again does not give a seasonally adjusted CPI.

Why not rebuild an index from the month-on-month rates: it would carry rounding error (rates have one decimal) and, because ESS's own rates contradict each other in two months, the rebuilt index would disagree with the published year-on-year rates by about 2.7 points for 11 months. This was tested and rejected.

**Result: no seasonally adjusted series is produced from ESS data.** This is deliberate.

## What is implemented

1. **Suitability gate** (`adjustment/gate.py`): refuses any series that is not an index level, or has fewer than 24 (STL) or 36 (X-13) consecutive months; warns about gaps, calendar months with fewer than 3 observations, fewer than 60 observations, and known inconsistencies. Thresholds are in `config/settings.toml`.
2. **X-13ARIMA-SEATS** (candidate method, `adjustment/x13.py`): automatic ARIMA model selection, outlier detection and X-11 filters. Saves seasonal factors, adjusted series, trend and irregular, and reads diagnostics (M1-M11, Q, stable-seasonality F test, model, AICc). Method and settings are recorded with every run.
3. **STL** (`adjustment/stl_adjust.py`): exploratory only; reports seasonal and trend strength.
4. **Runner** (`adjustment/runner.py`): runs a method only if the gate allows it; otherwise returns the reason; original series is never modified; every result carries a label ("EXPERIMENTAL" or "SYNTHETIC DEMONSTRATION").
5. **Seasonality screening** for the published month-on-month rates (month-of-year profile, Kruskal-Wallis test). With 33 observations, each calendar month has 2-3 values, so the test has very low power. Result: p = 0.053. This is **not** evidence for or against seasonality and is not a seasonal adjustment. The profile shows the highest average monthly changes in March (3.0%), September (2.2%) and October (1.8%), against under 1% in several other months; this is a hypothesis to test when more data are available, not a finding.

## Synthetic demonstration

To show the methods work, a clearly labelled synthetic index (96 months, known seasonal pattern, random noise) is generated in `adjustment/demo.py` and in the dashboard. Both X-13 and STL recover the known pattern (correlation 0.997 for X-13 and 0.996 for STL with the default settings; the January factor was estimated at 0.986 against a true 0.988; tests require above 0.9). This proves the software, **not** that ESS data are seasonal.
Synthetic data are never stored with ESS observations and every output carries the label.

## Status of the method

X-13ARIMA-SEATS is a recognised method but remains **a candidate**. Its suitability for ESS CPI, treatment of Ethiopian harvest and holiday effects (moving holidays are not standard X-13 regressors), and the planned rebasing must be reviewed with the ESS statistical supervisor before any output is called official. TRAMO-SEATS (JDemetra+) was not implemented because it requires Java tooling; it can be added behind the same runner interface.

## What would make adjustment possible

1. Earlier bulletins that print **monthly CPI index levels** (a different, older layout) giving at least 36, preferably 60+, consecutive months, plus a parser for that layout.
2. ESS confirmation of the correct values where bulletins disagree, and of base and coverage changes (including the planned rebasing).
3. An approved method for linking series across a base change.
