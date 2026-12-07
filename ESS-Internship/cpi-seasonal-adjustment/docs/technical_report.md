# Technical report (current state)

**Scope.** Offline Python system that extracts, validates and analyses ESS CPI bulletin PDFs and tests seasonal-adjustment suitability.
**Data.** 21 official bulletins (issues 15/2017 to 35/2018; September 2024 to May 2026), 3,419 extracted values, 33 combined months (September 2023 to May 2026).
**Method.** Word-position table reconstruction (PyMuPDF), Ethiopian-calendar conversion (own plain-Python implementation), rule-based validation, DuckDB with an append-only review log, Streamlit/Plotly dashboard, X-13ARIMA-SEATS and STL behind a suitability gate.
**Results.** Extraction passes structural checks on all 21 files (row and column counts, period sequence, text-versus-table agreement); selected values were verified against the printed PDF pages; 41 validation messages, no errors; two published-rate contradictions and 14 cross-bulletin differences identified.
**Seasonal adjustment.** Not possible on the supplied ESS data (no index levels; 33 months). Methods validated on synthetic data only.
**Quality.** 50 automated tests passing on Linux; dashboard pages run without exceptions.
**Risks.** Windows not yet verified; calendar interpretation to confirm; X-13 suitability for ESS to be reviewed by the statistical supervisor.
**Recommended next steps.** (1) Run on Windows. (2) Obtain older bulletins that print monthly index levels and add that parser. (3) ESS review of the findings. (4) Decide the approved adjustment method and the linking approach across rebasing.
