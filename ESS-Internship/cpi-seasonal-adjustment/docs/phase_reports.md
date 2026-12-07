# Phase reports

Template per phase: objective, tasks, tools and why, how it works, input/output, testing, results, problems, limitations, next steps.

## Phase 0 Requirements and feasibility (done)
* **Objective:** learn what the PDFs contain and whether seasonal adjustment is feasible.
* **Tasks:** inspected all 21 PDFs (pages, text layer, tables, labels, calendar), compared extraction tools, checked what the data can support.
* **Tools:** PyMuPDF, pdfplumber, Camelot (comparison only).
* **Results:** every PDF has a text layer; 5 tables per bulletin; 33 months combined; **no monthly index levels** (rates and a moving-average index only); Ethiopian year numbers with Gregorian month names.
* **Problems:** built-in table finders split numbers; labels have typos; the printed first label is sometimes wrong.
* **Limitations / next:** seasonal adjustment is not feasible with these files (see methodology). Proceed to build the pipeline anyway, since extraction and validation have value and the adjustment machinery can be proven on synthetic data.

## Phase 1 Environment and project setup (done, Linux-verified)
* **Tasks:** folder structure, `pyproject.toml`, settings file, logging, `.gitignore`, requirements, Windows scripts. Python 3.12.3.
* **Testing:** installs and imports cleanly; the whole test suite runs. **Not yet run on your Windows PC.**
* **Next:** run `setup_windows.bat` and report any error text.

## Phase 2 PDF exploration and extraction (done)
* **How it works:** see `extraction_methodology.md`. Words with coordinates -> tables -> Ethiopian months -> long-format observations.
* **Output:** 3,419 values with provenance, saved to DuckDB and `data/extracted/*.csv`.
* **Testing:** all 21 files parse with no errors; known values (for example September EFY2018 general inflation 13.2) match the PDF; every value has page and bounding box.
* **Problems found and fixed:** abbreviated month names; first-label typos (period now anchored on the last label); a stray sentence read as a table row; year-less first label.
* **Limitations:** figures (charts) are images and are not read.

## Phase 3 ML-assisted processing (done where justified)
* Rule-based extraction confidence (validation flags); unsupervised anomaly flags. **No model trained; no metrics claimed.** See `machine_learning_methodology.md`.

## Phase 4 Cleaning, validation and historical dataset (done)
* 7 kinds of messages, 41 in total, no errors; consolidated 33-month series; review workflow with audit trail; all findings listed in `validation_methodology.md`.
* **Next:** ESS to resolve the two year-on-year/month-on-month contradictions and the 14 differences between bulletins.

## Phase 5 Time-series analysis (done to the extent the data allow)
* Month and year changes as published, coverage, month-of-year profile, anomaly flags, charts. Trend/seasonal/irregular decomposition is only possible on index levels (demonstrated on synthetic data).

## Phase 6 Seasonal adjustment (machinery done; ESS adjustment not possible)
* Gate, X-13, STL, diagnostics, original/adjusted comparison implemented and tested on synthetic data. For ESS data the gate refuses, with reasons. **Next:** obtain older index-level bulletins.

## Phase 7 Dashboard (done)
* 8 pages with KPI cards, interactive Plotly charts, filters, PDF highlight preview, review form, empty states, banners. Tested with Streamlit's test runner and visually in a browser.

## Phase 8 Reports and exports (done)
* CSV, Excel (README sheet) and PDF report (methodology, period, sources, processing date, validation, suitability).

## Phase 9 Testing and QA (done for Linux; 50 tests)
* See `testing.md`. **Next:** run on Windows, add browser interaction tests.

## Phase 10 Handover (in progress)
* README, user manual, docs, notebooks, scripts done. **Still to do:** Windows verification, final technical report and presentation with your supervisor's feedback (outline in `presentation_outline.md`).
