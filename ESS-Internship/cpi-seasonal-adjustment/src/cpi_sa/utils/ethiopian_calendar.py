"""Ethiopian calendar helpers.

Why this module exists
----------------------
ESS bulletins from EFY2017 and EFY2018 label months with Gregorian names but number
years in the Ethiopian calendar, for example "September EFY2018". The Ethiopian year
starts on Meskerem 1 (11 or 12 September), so "September EFY2018" is the first
Ethiopian month of year 2018, which falls in September 2025 in the Gregorian calendar.

Conversion uses the standard Julian-Day-Number algorithm for the Ethiopian calendar, implemented
here in plain Python (no third-party calendar library, so nothing extra can fail to install). It is
cross-checked in the tests against the `convertdate` library for every day from 2000 to 2040 EC when
that library is available. The mapping from a printed label to a month is an interpretation and is
configurable; see config/settings.toml.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date


ET_MONTHS = [
    "Meskerem", "Tikimt", "Hidar", "Tahsas", "Tir", "Yekatit",
    "Megabit", "Miazia", "Ginbot", "Sene", "Hamle", "Nehase", "Pagume",
]

# ESS prints the Gregorian month name that matches the start of each Ethiopian month.
_GREG_NAME_TO_ET_MONTH = {
    "september": 1, "october": 2, "november": 3, "december": 4,
    "january": 5, "february": 6, "march": 7, "april": 8,
    "may": 9, "june": 10, "july": 11, "august": 12,
}


@dataclass(frozen=True)
class EthiopianPeriod:
    """One Ethiopian month with its Gregorian equivalents."""
    ec_year: int
    ec_month: int            # 1 = Meskerem ... 12 = Nehase
    ref_month: str           # 'YYYY-MM' of the Gregorian month named in the bulletin
    start_date: date         # first day of the Ethiopian month, Gregorian
    end_date: date           # last day of the Ethiopian month, Gregorian

    @property
    def ec_label(self) -> str:
        return f"{ET_MONTHS[self.ec_month - 1]} {self.ec_year}"


_ET_JDN_BASE = 1723856  # Julian Day Number used by the standard Ethiopian-calendar formulas


def _ec_to_jdn(year: int, month: int, day: int) -> int:
    return _ET_JDN_BASE + 365 + 365 * (year - 1) + year // 4 + 30 * month + day - 31


def _jdn_to_ec(jdn: int) -> tuple[int, int, int]:
    r = (jdn - _ET_JDN_BASE) % 1461
    n = r % 365 + 365 * (r // 1460)
    year = 4 * ((jdn - _ET_JDN_BASE) // 1461) + r // 365 - r // 1460
    return year, n // 30 + 1, n % 30 + 1


def _gregorian_to_jdn(y: int, m: int, d: int) -> int:
    a = (14 - m) // 12
    yy = y + 4800 - a
    mm = m + 12 * a - 3
    return d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045


def _jdn_to_gregorian(jdn: int) -> tuple[int, int, int]:
    f = jdn + 1401 + (((4 * jdn + 274277) // 146097) * 3) // 4 - 38
    e = 4 * f + 3
    g = (e % 1461) // 4
    h = 5 * g + 2
    day = (h % 153) // 5 + 1
    month = ((h // 153 + 2) % 12) + 1
    year = e // 1461 - 4716 + (12 + 2 - month) // 12
    return year, month, day


def ec_to_gregorian(year: int, month: int, day: int) -> date:
    """Convert an Ethiopian date (month 1..13) to a Gregorian date."""
    y, m, d = _jdn_to_gregorian(_ec_to_jdn(year, month, day))
    return date(y, m, d)


def gregorian_to_ec(d: date) -> tuple[int, int, int]:
    """Convert a Gregorian date to (Ethiopian year, month 1..13, day)."""
    return _jdn_to_ec(_gregorian_to_jdn(d.year, d.month, d.day))


def is_ec_leap_year(year: int) -> bool:
    """Ethiopian leap years are those with year % 4 == 3 (Pagume has 6 days)."""
    return year % 4 == 3


_ABBREV = {k[:3]: v for k, v in _GREG_NAME_TO_ET_MONTH.items()}


def month_name_to_ec_month(name: str) -> int:
    """Map a printed month name ('September', 'Sept', 'Sep') to the Ethiopian month number."""
    key = name.strip().lower().rstrip(".")
    if key in _GREG_NAME_TO_ET_MONTH:
        return _GREG_NAME_TO_ET_MONTH[key]
    if key[:3] in _ABBREV and (key == key[:3] or key == "sept"):
        return _ABBREV[key[:3]]
    raise ValueError(f"Unrecognised month name: {name!r}")


def gregorian_year_for(ec_year: int, ec_month: int) -> int:
    """Gregorian year of the Gregorian month named in the bulletin.

    Meskerem..Tahsas (September..December) -> EC year + 7
    Tir..Nehase (January..August)          -> EC year + 8
    """
    return ec_year + 7 if ec_month <= 4 else ec_year + 8


def make_period(ec_year: int, ec_month: int) -> EthiopianPeriod:
    if not 1 <= ec_month <= 12:
        raise ValueError("ec_month must be 1..12 (Pagume has no CPI observation)")
    greg_month = (ec_month + 7) % 12 + 1  # Meskerem -> 9 (September)
    start = ec_to_gregorian(ec_year, ec_month, 1)
    end = ec_to_gregorian(ec_year, ec_month + 1, 1)
    end = date.fromordinal(end.toordinal() - 1)
    return EthiopianPeriod(
        ec_year=ec_year,
        ec_month=ec_month,
        ref_month=f"{gregorian_year_for(ec_year, ec_month)}-{greg_month:02d}",
        start_date=start,
        end_date=end,
    )


def period_from_label(month_name: str, ec_year: int) -> EthiopianPeriod:
    """Convert a printed label such as ('September', 2018) into an EthiopianPeriod."""
    return make_period(ec_year, month_name_to_ec_month(month_name))


def next_period(p: EthiopianPeriod) -> EthiopianPeriod:
    if p.ec_month == 12:
        return make_period(p.ec_year + 1, 1)
    return make_period(p.ec_year, p.ec_month + 1)


def month_sequence(first: EthiopianPeriod, n: int) -> list[EthiopianPeriod]:
    out = [first]
    for _ in range(n - 1):
        out.append(next_period(out[-1]))
    return out


def ref_month_to_period(ref_month: str) -> EthiopianPeriod:
    """Inverse of EthiopianPeriod.ref_month ('2025-09' -> Meskerem 2018)."""
    y, m = (int(x) for x in ref_month.split("-"))
    et_month = ((m - 9) % 12) + 1
    ec_year = y - 7 if et_month <= 4 else y - 8
    return make_period(ec_year, et_month)


def shift_period(p: EthiopianPeriod, k: int) -> EthiopianPeriod:
    """Return the period k months after p (k may be negative). Pagume is skipped."""
    idx = p.ec_year * 12 + (p.ec_month - 1) + k
    return make_period(idx // 12, idx % 12 + 1)
