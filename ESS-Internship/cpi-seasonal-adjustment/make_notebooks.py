"""Generates the five explanatory notebooks. Run once: python make_notebooks.py"""
import nbformat as nbf
from nbclient import NotebookClient

def nb(cells):
    n = nbf.v4.new_notebook()
    n.cells = [nbf.v4.new_markdown_cell(c) if k == "md" else nbf.v4.new_code_cell(c) for k, c in cells]
    n.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    return n

SETUP = ("code", "import sys, pathlib\nROOT = pathlib.Path.cwd().parent if pathlib.Path.cwd().name == 'notebooks' else pathlib.Path.cwd()\nsys.path.insert(0, str(ROOT / 'src'))\nfrom cpi_sa.utils.config import DATA_RAW\nimport pandas as pd\npd.set_option('display.width', 160)\nprint('PDFs found:', len(list(DATA_RAW.glob('*.pdf'))))")

books = {
"01_pdf_exploration": [
 ("md", "# 01 PDF exploration\n**Goal:** look inside the ESS bulletins before extracting anything. We check how many pages each PDF has and whether the text can be selected (if not, OCR would be needed)."),
 SETUP,
 ("md", "## Step 1: pages and text layer\n`page_text_stats` counts characters per page. Zero would mean a scanned image. **Expected output:** every file has many characters on every page."),
 ("code", "from cpi_sa.extraction.pdf_words import page_text_stats\nrows = []\nfor f in sorted(DATA_RAW.glob('*.pdf')):\n    s = page_text_stats(f)\n    rows.append((f.name[:48], len(s), min(s)))\npd.DataFrame(rows, columns=['file', 'pages', 'min_chars_on_a_page'])"),
 ("md", "## Step 2: look at the words and their positions\nA PDF stores each word with an x/y position. We rebuild tables from these positions. **Common mistake:** reading the page as plain text loses the table structure."),
 ("code", "from cpi_sa.extraction.pdf_words import read_pages\nf = DATA_RAW / '1.inflation-report-sept-efy-2018-final.pdf'\nwords = read_pages(f)[1]\npd.DataFrame([(w.text, round(w.x0), round(w.y0)) for w in words[60:90]], columns=['word', 'x', 'y'])"),
],
"02_pdf_extraction": [
 ("md", "# 02 PDF extraction\n**Goal:** turn one bulletin into a table of observations, each with its page and position."),
 SETUP,
 ("md", "## Step 1: parse one bulletin\n`parse_bulletin` returns observations, any extraction issues, and metadata. **Expected:** about 160 observations and no errors."),
 ("code", "from cpi_sa.extraction.bulletin_parser import parse_bulletin\nr = parse_bulletin(DATA_RAW / '1.inflation-report-sept-efy-2018-final.pdf')\nprint(len(r.observations), 'observations;', len(r.issues), 'issues')\nr.observations.head()"),
 ("md", "## Step 2: Ethiopian calendar\nThe bulletin prints 'September EFY2018'. The year number is Ethiopian, so this is Meskerem 2018, which begins on 11 September 2025."),
 ("code", "from cpi_sa.utils.ethiopian_calendar import period_from_label\np = period_from_label('September', 2018)\nprint(p.ec_label, p.start_date, p.end_date, p.ref_month)"),
 ("md", "## Step 3: every value is traceable\nThe columns `page`, `x0..y1` and `value_raw` point to the exact place in the PDF."),
 ("code", "r.observations.query(\"table_id=='T1' and indicator=='general' and period_kind=='monthly'\")[['period_printed','ref_month','value','value_raw','page','x0','y0']].tail(5)"),
],
"03_data_validation": [
 ("md", "# 03 Data validation\n**Goal:** run the checks across all bulletins and read what they say. A flag means 'look at this', not 'this is wrong'."),
 SETUP,
 ("md", "## Step 1: process every bulletin\nThe pipeline parses all PDFs, stores them in DuckDB and runs the checks. **Expected:** 21 documents, 3,419 observations, 41 messages."),
 ("code", "from cpi_sa.pipeline import process_folder\nsummary = process_folder()\nsummary"),
 ("md", "## Step 2: what was found\nGroup the messages by check. The two `yoy_mom_identity` rows are months where ESS's own published month-on-month and year-on-year rates disagree."),
 ("code", "from cpi_sa.database.store import Store\ns = Store()\niss = s.issues(); s.close()\niss.groupby(['severity','check_id']).size()"),
 ("code", "iss[iss.check_id.isin(['yoy_mom_identity','text_vs_table'])][['check_id','ref_month','detail']]"),
],
"04_time_series_analysis": [
 ("md", "# 04 Time-series analysis\n**Goal:** combine the bulletins into one series and look at it. We use the published rates exactly as printed."),
 SETUP,
 ("code", "from cpi_sa.database.store import Store\nfrom cpi_sa.pipeline import consolidate_latest\nfrom cpi_sa.analysis.series import to_monthly_series, coverage, seasonality_screen\ns = Store(); cons = consolidate_latest(s.effective_observations()); s.close()\nyoy = to_monthly_series(cons, 'general', 'yoy_inflation_pct')\ncoverage(yoy)"),
 ("md", "## Coverage\n33 consecutive months, no gaps. **Why it matters:** seasonal adjustment needs at least 36."),
 ("code", "yoy.plot(title='General year-on-year inflation (%), as published');"),
 ("md", "## Month-of-year screening\nWith 2-3 observations per calendar month this is only a screen. A p-value near 0.05 is not proof either way."),
 ("code", "mom = to_monthly_series(cons, 'general', 'mom_inflation_pct')\nsc = seasonality_screen(mom)\nprint('p-value:', round(sc['p_value'], 3)); print(sc['caution'])\nsc['profile'].round(2)"),
],
"05_seasonal_adjustment": [
 ("md", "# 05 Seasonal adjustment\n**Goal:** see (1) why ESS data cannot be adjusted yet and (2) that the method works on a long enough series. Part 2 uses **synthetic** data and is labelled as such."),
 SETUP,
 ("md", "## Part 1: ask the suitability gate about the real ESS series"),
 ("code", "from cpi_sa.database.store import Store\nfrom cpi_sa.pipeline import consolidate_latest\nfrom cpi_sa.analysis.series import candidate_series, to_monthly_series, series_kind\nfrom cpi_sa.adjustment.gate import assess_series\ns = Store(); cons = consolidate_latest(s.effective_observations()); s.close()\nrows = []\nfor ind, meas in candidate_series(cons):\n    r = assess_series(to_monthly_series(cons, ind, meas), series_kind(meas), f'{ind}:{meas}')\n    rows.append((r.series_key, r.kind, r.n_obs, r.decision, r.reasons[0][:70]))\npd.DataFrame(rows, columns=['series','type','months','decision','reason'])"),
 ("md", "**Reading the output:** every series is 'not_suitable' because none is an index level."),
 ("md", "## Part 2: SYNTHETIC demonstration (not ESS data)\nWe build a series with a known seasonal pattern and check that X-13 finds it."),
 ("code", "import numpy as np\nfrom cpi_sa.adjustment.demo import make_demo_index, TRUE_SEASONAL, DEMO_LABEL\nfrom cpi_sa.adjustment.runner import run_adjustment\nprint(DEMO_LABEL)\nrun = run_adjustment(make_demo_index(96), 'index_level', 'x13', 'synthetic', data_source='synthetic_demo')\nprint(run['status'], run['diagnostics'].get('arima_model'))\nres = run['results']\nest = res.groupby(pd.PeriodIndex(res.ref_month, freq='M').month).seasonal_factor.mean()\nprint('correlation with the true pattern:', round(float(np.corrcoef(est, np.exp(TRUE_SEASONAL))[0,1]), 3))"),
 ("code", "res[['original','adjusted']].plot(title='SYNTHETIC DEMONSTRATION: original vs seasonally adjusted');"),
],
}
import pathlib
out = pathlib.Path("notebooks"); out.mkdir(exist_ok=True)
for name, cells in books.items():
    n = nb(cells)
    NotebookClient(n, timeout=300, kernel_name="python3", resources={"metadata": {"path": str(out)}}).execute()
    nbf.write(n, out / f"{name}.ipynb")
    print("ok", name)
