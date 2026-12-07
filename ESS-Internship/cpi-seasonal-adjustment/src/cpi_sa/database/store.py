"""DuckDB storage.

Why DuckDB: one local file, SQL, fast analytical queries, direct pandas integration, works offline
on Windows. Original extracted values are never updated: manual corrections are appended to the
`reviews` table and applied by the `effective_observations` view, so the audit trail is complete.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

import duckdb
import pandas as pd

from cpi_sa.utils.config import DB_PATH, get_logger

log = get_logger("cpi_sa.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
  file_name VARCHAR PRIMARY KEY, sha256 VARCHAR, n_pages INTEGER, issue_no VARCHAR, website_printed VARCHAR,
  layout_family VARCHAR, bulletin_ref_month VARCHAR, needs_ocr BOOLEAN, status VARCHAR, error VARCHAR,
  n_observations INTEGER, uploaded_at TIMESTAMP, processed_at TIMESTAMP);
CREATE TABLE IF NOT EXISTS observations (
  obs_id VARCHAR PRIMARY KEY, source_file VARCHAR, bulletin_ref_month VARCHAR, table_id VARCHAR, indicator VARCHAR,
  item VARCHAR, measure VARCHAR, period_kind VARCHAR, period_printed VARCHAR, ec_year INTEGER, ec_month INTEGER,
  ref_month VARCHAR, value DOUBLE, value_raw VARCHAR, page INTEGER, x0 DOUBLE, y0 DOUBLE, x1 DOUBLE, y1 DOUBLE,
  row_order INTEGER);
CREATE TABLE IF NOT EXISTS issues (
  issue_id VARCHAR PRIMARY KEY, check_id VARCHAR, level VARCHAR, severity VARCHAR, source_file VARCHAR,
  table_id VARCHAR, ref_month VARCHAR, indicator VARCHAR, measure VARCHAR, expected DOUBLE, observed DOUBLE,
  detail VARCHAR);
CREATE TABLE IF NOT EXISTS reviews (
  review_id VARCHAR PRIMARY KEY, obs_id VARCHAR, action VARCHAR, corrected_value DOUBLE, note VARCHAR,
  reviewer VARCHAR, created_at TIMESTAMP);
CREATE TABLE IF NOT EXISTS adjustment_runs (
  run_id VARCHAR PRIMARY KEY, created_at TIMESTAMP, series_key VARCHAR, data_source VARCHAR, method VARCHAR,
  settings VARCHAR, status VARCHAR, suitability VARCHAR, diagnostics VARCHAR, label VARCHAR);
CREATE TABLE IF NOT EXISTS adjustment_results (
  run_id VARCHAR, ref_month VARCHAR, original DOUBLE, adjusted DOUBLE, seasonal_factor DOUBLE, trend DOUBLE,
  irregular DOUBLE);
"""

EFFECTIVE_SQL = """
WITH latest AS (
  SELECT * FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY obs_id ORDER BY created_at DESC, review_id DESC) rn
                 FROM reviews) WHERE rn = 1)
SELECT o.*, COALESCE(l.action, 'unreviewed') AS review_status,
       CASE WHEN l.action = 'correct' THEN l.corrected_value ELSE o.value END AS effective_value,
       o.value AS value_original, l.note AS review_note, l.reviewer
FROM observations o LEFT JOIN latest l USING (obs_id)
"""


def make_obs_id(r) -> str:
    key = f"{r['source_file']}|{r['table_id']}|{r['indicator']}|{r['item']}|{r['measure']}|{r['period_kind']}|{r['row_order']}"
    return hashlib.sha1(key.encode()).hexdigest()[:16]


class Store:
    def __init__(self, path: Path | str = DB_PATH):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.con = duckdb.connect(self.path)
        self.con.execute(SCHEMA)

    def close(self):
        self.con.close()

    # ---- documents / observations
    def upsert_document(self, meta: dict, status: str, error: str | None, n_obs: int, uploaded_at=None):
        now = datetime.now()
        issue = meta.get("issue_no") or ""
        layout = f"EFY{issue.split('/')[1]} series" if "/" in issue else "unknown"
        self.con.execute("DELETE FROM documents WHERE file_name = ?", [meta["file_name"]])
        self.con.execute("INSERT INTO documents VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                         [meta["file_name"], meta.get("sha256"), meta.get("n_pages"), meta.get("issue_no"),
                          meta.get("website_printed"), layout, meta.get("bulletin_ref_month"),
                          bool(meta.get("needs_ocr")), status, error, n_obs, uploaded_at or now, now])

    def replace_observations(self, file_name: str, df: pd.DataFrame):
        self.con.execute("DELETE FROM observations WHERE source_file = ?", [file_name])
        if df.empty:
            return
        d = df.copy()
        d["obs_id"] = d.apply(make_obs_id, axis=1)
        cols = ["obs_id", "source_file", "bulletin_ref_month", "table_id", "indicator", "item", "measure", "period_kind",
                "period_printed", "ec_year", "ec_month", "ref_month", "value", "value_raw", "page", "x0", "y0", "x1", "y1", "row_order"]
        d = d[cols]
        self.con.register("tmp_obs", d)
        self.con.execute("INSERT INTO observations SELECT * FROM tmp_obs")
        self.con.unregister("tmp_obs")

    def replace_issues(self, issues: pd.DataFrame):
        self.con.execute("DELETE FROM issues")
        if issues.empty:
            return
        d = issues.copy()
        d["issue_id"] = [hashlib.sha1(f"{i}|{r.check_id}|{r.detail}".encode()).hexdigest()[:16] for i, r in enumerate(d.itertuples())]
        cols = ["issue_id", "check_id", "level", "severity", "source_file", "table_id", "ref_month", "indicator",
                "measure", "expected", "observed", "detail"]
        d = d[cols]
        self.con.register("tmp_iss", d)
        self.con.execute("INSERT INTO issues SELECT * FROM tmp_iss")
        self.con.unregister("tmp_iss")

    def delete_document(self, file_name: str):
        for t, col in [("observations", "source_file"), ("documents", "file_name")]:
            self.con.execute(f"DELETE FROM {t} WHERE {col} = ?", [file_name])

    # ---- reviews (append only)
    def add_review(self, obs_id: str, action: str, corrected_value: float | None = None, note: str = "", reviewer: str = "user"):
        if action not in {"approve", "correct", "flag", "reject"}:
            raise ValueError("action must be approve, correct, flag or reject")
        if action == "correct" and corrected_value is None:
            raise ValueError("a corrected value is required for action 'correct'")
        rid = hashlib.sha1(f"{obs_id}{datetime.now().isoformat()}{action}".encode()).hexdigest()[:16]
        self.con.execute("INSERT INTO reviews VALUES (?,?,?,?,?,?,?)",
                         [rid, obs_id, action, corrected_value, note, reviewer, datetime.now()])

    # ---- reads
    def df(self, sql: str, params: list | None = None) -> pd.DataFrame:
        return self.con.execute(sql, params or []).df()

    def documents(self) -> pd.DataFrame:
        return self.df("SELECT * FROM documents ORDER BY bulletin_ref_month, file_name")

    def effective_observations(self) -> pd.DataFrame:
        return self.df(EFFECTIVE_SQL)

    def issues(self) -> pd.DataFrame:
        return self.df("SELECT * FROM issues ORDER BY severity, check_id")

    def save_adjustment(self, run: dict, results: pd.DataFrame):
        self.con.execute("INSERT INTO adjustment_runs VALUES (?,?,?,?,?,?,?,?,?,?)",
                         [run["run_id"], datetime.now(), run["series_key"], run["data_source"], run["method"],
                          json.dumps(run.get("settings", {})), run["status"], json.dumps(run.get("suitability", {}), default=str),
                          json.dumps(run.get("diagnostics", {}), default=str), run.get("label", "")])
        if results is not None and not results.empty:
            r = results.copy()
            r.insert(0, "run_id", run["run_id"])
            self.con.register("tmp_res", r[["run_id", "ref_month", "original", "adjusted", "seasonal_factor", "trend", "irregular"]])
            self.con.execute("INSERT INTO adjustment_results SELECT * FROM tmp_res")
            self.con.unregister("tmp_res")
