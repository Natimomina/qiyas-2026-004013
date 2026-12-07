# Architecture and technical decisions

```
PDF (data/raw)  ->  ingestion (validate, hash, store unchanged)
                ->  extraction (PyMuPDF words -> tables, calendar conversion)
                ->  validation (checks -> issues)
                ->  database (DuckDB: documents, observations, issues, reviews, adjustment_*)
                ->  analysis (consolidation, coverage, screening) / ml (anomaly flags)
                ->  adjustment (gate -> X-13 | STL)
                ->  reporting (CSV, Excel, PDF)     -> dashboard (Streamlit + Plotly)
```

| Decision | Options considered | Choice and reason |
|---|---|---|
| PDF extraction | PyMuPDF `find_tables`, pdfplumber, Camelot, word-position reader | Word-position reader on PyMuPDF: exact on all 21 files, gives coordinates for traceability, verifies periods. Camelot/pdfplumber stay optional cross-checks (see `extraction_methodology.md`). |
| OCR | Tesseract, none | Not needed (text layer in all files); kept as optional. |
| Calendar | `convertdate`, other packages, own implementation | Own plain-Python implementation of the standard Ethiopian-calendar algorithm plus an explicit label mapping. `convertdate` was first used, but it pulls in an extra package (`pymeeus`) that failed to import on the owner's Windows setup, so it was removed; it remains only as an optional test cross-check. |
| Storage | CSV, SQLite, DuckDB, PostgreSQL | DuckDB: single local file, SQL, fast analytics, pandas friendly, no server. |
| Audit | overwrite, versioned columns, append-only log | Append-only `reviews`; originals never updated. |
| Dashboard | Streamlit, Dash, React + API | Streamlit + Plotly: fastest for a beginner to maintain, good enough for demonstration. A React front end would add a second codebase and build tooling without clear benefit yet. |
| Seasonal adjustment | X-13ARIMA-SEATS, TRAMO-SEATS, STL | X-13 as candidate, called directly (the `x13binary` build is not compatible with the statsmodels wrapper); STL for exploration; TRAMO-SEATS deferred (Java). |
| Anomaly detection | threshold rules, robust z-score, Isolation Forest | Robust z-score and Isolation Forest, both unsupervised, flag only. |
| Gate | adjust everything, adjust on request | Gate first: unsuitable series are refused with reasons. |

Configuration is in `config/settings.toml`. Logging goes to `logs/cpi_sa.log`.
