"""End-to-end processing: PDF -> observations -> validation -> database -> CSV.

Run from the project folder:
    python -m cpi_sa.pipeline run            # process every PDF in data/raw/ess_bulletins
    python -m cpi_sa.pipeline run --reset    # start from an empty database first
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from cpi_sa.database.store import Store
from cpi_sa.extraction.bulletin_parser import parse_bulletin
from cpi_sa.ingestion.documents import InvalidPdfError, validate_pdf
from cpi_sa.utils.config import DATA_EXTRACTED, DATA_RAW, DB_PATH, get_logger
from cpi_sa.validation.checks import COLUMNS, cross_table_identity, validate_bulletin, validate_collection

log = get_logger("cpi_sa.pipeline")


def consolidate_latest(obs: pd.DataFrame) -> pd.DataFrame:
    """One value per (indicator, measure, month): the value from the most recent bulletin.

    Other versions are kept in the observations table; n_versions and the min/max show where
    bulletins disagree. The choice of 'latest' is a configurable assumption, not an ESS rule.
    """
    m = obs[(obs.period_kind == "monthly") & (obs.table_id != "T2") & obs.ref_month.notna()].copy()
    val = "effective_value" if "effective_value" in m else "value"
    m = m.sort_values(["ref_month", "bulletin_ref_month"])
    g = m.groupby(["indicator", "measure", "ref_month"])
    out = g.agg(value=(val, "last"), source_file=("source_file", "last"), page=("page", "last"),
                table_id=("table_id", "last"), obs_id=("obs_id", "last") if "obs_id" in m else ("source_file", "last"),
                n_versions=(val, "size"), v_min=(val, "min"), v_max=(val, "max")).reset_index()
    out["differs_between_bulletins"] = (out.v_max - out.v_min) > 1e-9
    return out


def process_folder(folder: Path = DATA_RAW, store: Store | None = None, reset: bool = False) -> dict:
    own = store is None
    if reset and Path(DB_PATH).exists():
        Path(DB_PATH).unlink()
    store = store or Store()
    results, metas, issues, failed = [], [], [], []
    for f in sorted(Path(folder).glob("*.pdf")):
        try:
            validate_pdf(f)
            r = parse_bulletin(f)
        except (InvalidPdfError, Exception) as exc:  # noqa: BLE001 - report every failure, keep going
            log.error("Failed %s: %s", f.name, exc)
            failed.append((f.name, str(exc)))
            store.upsert_document({"file_name": f.name}, "failed", str(exc), 0)
            continue
        store.replace_observations(f.name, r.observations)
        store.upsert_document(r.meta, "processed", None, len(r.observations))
        results.append(r)
        metas.append(r.meta)
        issues += [dict(check_id=i["code"], level="bulletin", severity=i["severity"], source_file=i["source_file"],
                        detail=f"{i['where']}: {i['detail']}") for i in r.issues]
        issues += validate_bulletin(r.observations, r.meta)
        log.info("Processed %s: %d observations", f.name, len(r.observations))
    if results:
        obs = pd.concat([r.observations for r in results], ignore_index=True)
        issues += validate_collection(obs, metas)
        issues += cross_table_identity(consolidate_latest(obs.assign(obs_id="")))
    iss = pd.DataFrame(issues)
    for c in COLUMNS:
        if c not in iss:
            iss[c] = None
    store.replace_issues(iss[COLUMNS] if not iss.empty else iss)
    DATA_EXTRACTED.mkdir(parents=True, exist_ok=True)
    eff = store.effective_observations()
    eff.to_csv(DATA_EXTRACTED / "cpi_observations.csv", index=False)
    store.documents().to_csv(DATA_EXTRACTED / "cpi_documents.csv", index=False)
    store.issues().to_csv(DATA_EXTRACTED / "cpi_validation_issues.csv", index=False)
    summary = dict(documents=len(results), failed=failed, observations=len(eff), issues=len(iss))
    if own:
        store.close()
    return summary


def main():
    ap = argparse.ArgumentParser(prog="cpi_sa.pipeline")
    ap.add_argument("command", choices=["run"])
    ap.add_argument("--folder", default=str(DATA_RAW))
    ap.add_argument("--reset", action="store_true")
    a = ap.parse_args()
    print(process_folder(Path(a.folder), reset=a.reset))


if __name__ == "__main__":
    main()
