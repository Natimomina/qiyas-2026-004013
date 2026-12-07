import pandas as pd

from cpi_sa.validation.checks import cross_table_identity, flag_observations, month_from_filename


def long(yoy, mom, start="2024-01"):
    m = pd.period_range(start, periods=len(yoy), freq="M").astype(str)
    return pd.concat([pd.DataFrame(dict(indicator="general", measure="yoy_inflation_pct", ref_month=m, value=yoy)),
                      pd.DataFrame(dict(indicator="general", measure="mom_inflation_pct", ref_month=m, value=mom))])


def test_identity_passes_for_consistent_series():
    # constant 1% monthly -> YoY constant 12.68%; (1+y_t)/(1+y_t-1)=1 and (1+m)/(1+m)=1
    assert cross_table_identity(long([12.7] * 26, [1.0] * 26)) == []


def test_identity_flags_inconsistent_month():
    mom = [1.0] * 26
    mom[14] = 4.0          # one MoM jumps but YoY says nothing changed
    flagged = cross_table_identity(long([12.7] * 26, mom))
    assert any(f["ref_month"] == "2025-03" for f in flagged)


def test_filename_months():
    assert month_from_filename("1.inflation-report-sept-efy-2018-final.pdf") == "2025-09"
    assert month_from_filename("Inflation Report June 2017 final.pdf") == "2025-06"
    assert month_from_filename("1.Inflation Report Mar, EFY 2017 final.pdf") == "2025-03"
    assert month_from_filename("random.pdf") is None


def test_flag_observations_marks_matching_rows():
    obs = pd.DataFrame(dict(source_file=["a", "a"], table_id=["T1", "T1"], ref_month=["2025-01", "2025-02"], indicator=["general"] * 2, measure=["m"] * 2))
    iss = pd.DataFrame([dict(severity="warning", check_id="x", source_file="a", table_id="T1", ref_month="2025-01", indicator=None, measure=None)])
    out = flag_observations(obs, iss)
    assert out.n_flags.tolist() == [1, 0]
