# Limitations

1. **No seasonally adjusted ESS series can be produced** from the supplied bulletins (rates and moving-average index only; 33 months). See `seasonal_adjustment_methodology.md`.
2. **History is short:** 33 months (September 2023 to May 2026). Older bulletins were not supplied.
3. **No monthly index levels, regional CPI or group-level index levels** in these bulletins; figures 1-3 are images and are not read.
4. **Published inconsistencies** (2 year-on-year/month-on-month contradictions, 14 differences between bulletins, 1 narrative/table mismatch, several typos in labels). The system reports them; it cannot decide which value is right.
5. **"Latest bulletin wins"** is an assumption used to combine overlapping months. Differences are shown and all versions are stored.
6. **Calendar interpretation** (printed month name = Ethiopian month starting in it) is an assumption to confirm with ESS. Price collection may follow different dates.
7. **Extraction was verified on these 21 files.** A new layout may fail loudly (errors, not silent wrong numbers) and would need a parser extension.
8. **Machine learning is limited** to unsupervised anomaly flags; no trained model or accuracy figure exists.
9. **Naming conventions are internal**, not ESS standards.
10. **X-13 was run on Linux only** in development. Windows behaviour depends on the `x13binary` package or a downloaded `x13as.exe`.
11. **Dashboard** was tested with Streamlit's test runner and visually in a browser on Linux; it has not yet been exercised on the owner's Windows PC.
12. **Single user:** the local DuckDB file allows one writer at a time; there is no login.
