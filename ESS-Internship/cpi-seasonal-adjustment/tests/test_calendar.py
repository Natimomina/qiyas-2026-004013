from datetime import date

import pytest

from cpi_sa.utils.ethiopian_calendar import (ec_to_gregorian, gregorian_to_ec, is_ec_leap_year, make_period, month_name_to_ec_month,
                                              period_from_label, ref_month_to_period, shift_period)


@pytest.mark.parametrize("year,expected", [(2016, date(2023, 9, 12)), (2017, date(2024, 9, 11)), (2018, date(2025, 9, 11)),
                                           (2019, date(2026, 9, 11)), (2020, date(2027, 9, 12))])
def test_ethiopian_new_year_dates(year, expected):
    assert ec_to_gregorian(year, 1, 1) == expected


def test_cpi_base_month_is_december_2016():
    # ESS base "December EFY2009 = 100" corresponds to Tahsas 2009, which starts in December 2016.
    assert make_period(2009, 4).ref_month == "2016-12"
    assert ec_to_gregorian(2009, 4, 1) == date(2016, 12, 10)


def test_printed_labels_map_to_gregorian_months():
    assert period_from_label("September", 2018).ref_month == "2025-09"
    assert period_from_label("August", 2017).ref_month == "2025-08"
    assert period_from_label("January", 2018).ref_month == "2026-01"
    assert period_from_label("December", 2017).ref_month == "2024-12"


def test_abbreviations_and_errors():
    assert month_name_to_ec_month("Sept") == 1 and month_name_to_ec_month("Dec") == 4 and month_name_to_ec_month("jan") == 5
    with pytest.raises(ValueError):
        month_name_to_ec_month("Pagume")
    with pytest.raises(ValueError):
        make_period(2018, 13)


def test_round_trip_every_month():
    for y in range(2012, 2022):
        for m in range(1, 13):
            p = make_period(y, m)
            q = ref_month_to_period(p.ref_month)
            assert (q.ec_year, q.ec_month) == (y, m)


def test_shift_crosses_year_boundary_and_skips_pagume():
    p = period_from_label("August", 2016)           # Nehase 2016
    assert shift_period(p, 1).ref_month == "2024-09" and shift_period(p, 1).ec_year == 2017
    assert shift_period(p, -12).ref_month == "2023-08"
    assert shift_period(period_from_label("September", 2017), -1).ec_month == 12


def test_leap_year_and_gregorian_roundtrip():
    assert is_ec_leap_year(2019) and not is_ec_leap_year(2018)
    assert gregorian_to_ec(date(2025, 9, 11)) == (2018, 1, 1)
    assert gregorian_to_ec(date(2023, 9, 11)) == (2015, 13, 6)    # Pagume 6 in a leap year


def test_round_trip_every_day_2000_to_2040_ec():
    """Every Ethiopian date converts to Gregorian and back to the same date (13 months, leap years included)."""
    from datetime import timedelta
    d = ec_to_gregorian(2000, 1, 1)
    end = ec_to_gregorian(2041, 1, 1)
    prev = None
    while d < end:
        y, m, day = gregorian_to_ec(d)
        assert ec_to_gregorian(y, m, day) == d
        assert 1 <= m <= 13 and 1 <= day <= (30 if m < 13 else (6 if is_ec_leap_year(y) else 5))
        if prev:
            assert d == prev + timedelta(days=1)       # consecutive days stay consecutive
        prev = d
        d += timedelta(days=1)


def test_matches_convertdate_library_when_installed():
    """Independent cross-check; skipped if the optional `convertdate` package is not available."""
    pytest.importorskip("convertdate.coptic")
    from convertdate import coptic
    for year in range(2000, 2041):
        for month in range(1, 14):
            for day in (1, 15, 5 if month == 13 else 30):
                y, m, d = coptic.to_gregorian(year - 276, month, day)
                assert ec_to_gregorian(year, month, day) == date(y, m, d)
