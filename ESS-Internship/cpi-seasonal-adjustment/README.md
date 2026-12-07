# CPI Seasonal Adjustment System (ESS, experimental)

An offline Windows/Python application that reads **official ESS CPI bulletin PDFs**, extracts every table value with full
traceability (file, page, table, coordinates), validates the data, builds a combined historical dataset, analyses it, and
checks whether seasonal adjustment is statistically possible. It then presents everything in an interactive dashboard.

> **Experimental software. Not an official ESS product.** Naming conventions are internal, not ESS standards.

## Honest status (please read)

| Area | Status |
|---|---|
| PDF extraction of 21 supplied bulletins (EFY2017 issues 15-26, EFY2018 issues 27-35) | Working. 3,419 values, each traceable to a PDF page and position. No OCR needed (all PDFs have a text layer). |
| Ethiopian calendar conversion | Working and tested (plain-Python algorithm, every day from 2000 to 2040 EC round-trips, New Year anchors, EFY labels to Gregorian months). |
| Validation | Working: 41 messages (7 kinds). Two published month-on-month/year-on-year contradictions and 14 differences between bulletins are reported, not hidden. |
| Dashboard | Working: 8 pages (overview, documents, extraction and review with PDF highlight, validation, analysis, seasonal adjustment, reports, documentation). |
| Seasonal adjustment of **ESS data** | **Not possible with the supplied files.** They contain rates and a 12-month moving-average index, not monthly index levels, and only 33 months (X-13 needs 36+). The system says so and produces no adjusted ESS series. |
| Seasonal adjustment **method** | X-13ARIMA-SEATS and STL both run and recover a known pattern on clearly labelled **synthetic** data; ready for ESS series once enough index levels are supplied. |
| Machine learning | Unsupervised anomaly flags only (robust z-score, Isolation Forest). No model has been trained on labelled ESS data; no accuracy is claimed. |

## Quick start (Windows 11, Anaconda)

1. Open **Anaconda Prompt** and go to the project folder: `cd C:\path\to\cpi-seasonal-adjustment`
2. Run once: `setup_windows.bat` (creates the `cpi-sa` environment with Python 3.12, installs packages, processes the PDFs, runs the tests).
3. Start the app: `run_app.bat` (or `conda activate cpi-sa` then `streamlit run dashboard/app.py`). It opens at http://localhost:8501.

Manual alternative:
```
conda create -n cpi-sa python=3.12 -y
conda activate cpi-sa
pip install -r requirements.txt
pip install -e .
python -m cpi_sa.pipeline run --reset
streamlit run dashboard/app.py
```

The app works fully **offline** after installation.

## Where things are

| Folder | Purpose |
|---|---|
| `data/raw/ess_bulletins/` | Original ESS PDFs, never modified |
| `data/extracted/` | CSV outputs of the pipeline (observations, documents, validation issues) |
| `data/cpi.duckdb` | Local database (created by the pipeline) |
| `src/cpi_sa/` | Code: `ingestion`, `extraction`, `validation`, `database`, `analysis`, `adjustment`, `ml`, `reporting`, `utils` |
| `dashboard/` | Streamlit app (`app.py`, `views/`, `components/`, `styles/`) |
| `config/settings.toml` | Internal naming conventions and thresholds (editable) |
| `docs/` | Methodology, architecture, data inventory, limitations, user manual, phase reports |
| `notebooks/` | Five explanatory notebooks (run in order) |
| `tests/` | 50 automated tests (`python -m pytest`) |

## Adding more bulletins later

Upload PDFs on the **Documents** page, or copy them into `data/raw/ess_bulletins/` and run `python -m cpi_sa.pipeline run`.
Manual review decisions are kept. Older bulletins that print monthly index levels need a parser for their layout (see `docs/limitations.md`).

## X-13ARIMA-SEATS

`pip install x13binary` installs the program. This was verified on Linux only. If it is not found on your Windows PC, download
`x13as.exe` from the US Census Bureau, then set `X13_PATH` (see `.env.example`). Until X-13 is available the STL method still works.

## Troubleshooting

- `ModuleNotFoundError: cpi_sa` : run `pip install -e .` inside the project folder with the environment active.
- `IO Error ... database is locked` : only one program may write `data/cpi.duckdb` at a time; close other notebooks/apps using it.
- Port already in use : `streamlit run dashboard/app.py --server.port 8502`.
- A page shows "No data" : run `python -m cpi_sa.pipeline run`.
- X-13 not found : see the X-13 section above.
