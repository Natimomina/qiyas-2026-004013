# Testing

Run: `python -m pytest` (about 1-2 minutes). **50 tests, all passing** at the time of writing.

| File | What is tested |
|---|---|
| test_calendar.py | New Year anchors, base month, label mapping, abbreviations, round trips, Pagume, leap years |
| test_series.py | Inflation formulas, rejection of rates as levels, coverage and gaps, seasonal profile, screening caution |
| test_gate_and_adjustment.py | Gate rules, refusal and message, STL and X-13 recover the known synthetic seasonal pattern, original preserved, diagnostics present |
| test_anomaly.py | Injected spike flagged, constant series not flagged, short series |
| test_ingestion_and_db.py | Bad uploads rejected, originals stored unchanged and de-duplicated, review audit trail, reprocessing keeps reviews |
| test_validation_units.py | Identity check passes/fails on constructed series, file-name month parsing, flag mapping |
| test_parser_integration.py (real PDFs) | All 21 files parse without errors, table shapes, known values read from the PDF, traceability fields, calendar vs file names, consecutive months, the documented findings (14 differences, 2 contradictions, 1 text mismatch) |
| test_reporting_and_dashboard.py | Excel and PDF generation; every dashboard page runs without exceptions |

Synthetic data appear only in adjustment tests and the labelled demonstration. They are never mixed with ESS observations.
Not covered yet: Windows run, browser interaction tests of the review form, performance with hundreds of PDFs.
