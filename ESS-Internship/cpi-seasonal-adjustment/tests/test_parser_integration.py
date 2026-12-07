import pandas as pd
import pytest

from cpi_sa.pipeline import consolidate_latest
from cpi_sa.validation.checks import (cross_table_identity, month_from_filename, validate_bulletin, validate_collection)

pytestmark = pytest.mark.integration


def test_all_21_bulletins_parse_without_errors(parsed):
    assert len(parsed) == 21
    for name, r in parsed.items():
        errors = [i for i in r.issues if i["severity"] == "error"]
        assert not errors, (name, errors)
        assert not r.meta["needs_ocr"] and r.meta["bulletin_ref_month"]


def test_table_shapes(parsed):
    for name, r in parsed.items():
        o = r.observations
        t1 = o[(o.table_id == "T1") & (o.period_kind == "monthly")]
        assert t1.groupby("indicator").size().eq(13).all(), name
        assert len(o[o.table_id == "T2"]) == 36, name
        assert o[o.table_id == "T3"].shape[0] in (13, 14), name
        assert o[o.table_id.isin(["T4", "T5"])].groupby(["table_id", "measure", "indicator"]).size().isin([13]).all(), name


def test_known_values_against_the_pdf(parsed):
    r = parsed["1.inflation-report-sept-efy-2018-final.pdf"].observations
    def v(table, ind, meas, ref):
        d = r[(r.table_id == table) & (r.indicator == ind) & (r.measure == meas) & (r.ref_month == ref)]
        assert len(d) == 1
        return d.value.iloc[0]
    assert v("T1", "general", "yoy_inflation_pct", "2025-09") == 13.2     # September EFY2018
    assert v("T1", "food", "yoy_inflation_pct", "2025-09") == 12.1
    assert v("T1", "non_food", "yoy_inflation_pct", "2025-09") == 14.8
    assert v("T3", "general", "mom_inflation_pct", "2025-09") == 2.0
    assert v("T1", "general", "yoy_inflation_pct", "2024-09") == 17.5     # September EFY2017
    r2 = parsed["1.inflation-report-aug-efy-2017-final.pdf"].observations
    ma = r2[(r2.measure == "ma12_cpi_index")].sort_values("ref_month")
    assert ma.value.iloc[0] == 438.9 and ma.value.iloc[-1] == 506.2


def test_every_value_is_traceable(parsed):
    o = pd.concat(r.observations for r in parsed.values())
    assert len(o) == 3419
    assert o[["source_file", "page", "table_id", "value_raw", "x0", "y0", "x1", "y1"]].notna().all().all()
    assert o.apply(lambda r: float(r.value_raw) == r.value, axis=1).all()


def test_calendar_labels_match_filenames(parsed):
    for name, r in parsed.items():
        assert month_from_filename(name) == r.meta["bulletin_ref_month"], name


def test_bulletin_months_are_consecutive(parsed):
    months = sorted(r.meta["bulletin_ref_month"] for r in parsed.values())
    assert months[0] == "2024-09" and months[-1] == "2026-05"
    assert list(pd.period_range(months[0], months[-1], freq="M").astype(str)) == months


def test_known_findings_are_reported(parsed):
    obs = pd.concat(r.observations for r in parsed.values())
    cons = consolidate_latest(obs.assign(obs_id=""))
    assert len(cons[cons.indicator == "general"].query("measure == 'yoy_inflation_pct'")) == 33
    ident = cross_table_identity(cons)
    assert sorted(i["ref_month"] for i in ident) == ["2024-11", "2025-10"]
    coll = validate_collection(obs, [r.meta for r in parsed.values()])
    assert sum(i["check_id"] == "vintage_difference" for i in coll) == 14
    assert not any(i["severity"] == "error" for i in coll)
    sept = parsed["1.Inflation-Report-Sep-EFY-2017-final.pdf"]
    msgs = validate_bulletin(sept.observations, sept.meta)
    assert any(i["check_id"] == "text_vs_table" for i in msgs)     # narrative says 17.2, table says 17.5
