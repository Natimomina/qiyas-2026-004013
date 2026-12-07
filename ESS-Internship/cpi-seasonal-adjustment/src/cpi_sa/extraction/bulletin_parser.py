"""Parser for ESS monthly CPI bulletins (EFY2017 and EFY2018 layouts).

Both layouts contain five tables:
  Table 1  General, food and non-food year-on-year inflation (13 months + annual rows)
  Table 2  Major sub-divisions: weight, year-on-year and month-on-month change (bulletin month)
  Table 3  General month-to-month inflation (13 months)
  Table 4  12-month moving average of the overall CPI and of overall inflation (13 months)
  Table 5  12-month moving average food and non-food inflation (13 months)

Every value keeps its page, table, printed row label, raw text and bounding box so that it can
be traced back to the PDF. Nothing is estimated or filled in.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from cpi_sa.extraction.pdf_words import Word, flat_text, page_text_stats, read_pages, sha256_of
from cpi_sa.utils.config import get_logger
from cpi_sa.utils.ethiopian_calendar import (EthiopianPeriod, make_period, month_name_to_ec_month,
                                              period_from_label, shift_period)

log = get_logger("cpi_sa.parser")

MONTHS = ("january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sept|sep|oct|nov|dec")
MONTH_RE = re.compile(rf"^({MONTHS})(-?EFY)?(\d{{4}})?$", re.I)
VALUE_RE = re.compile(r"^-?\d+\.\d$")          # values are printed with exactly one decimal
YEAR_RE = re.compile(r"^\d{4}$")

TABLE_CAPTIONS = {1: "Table1", 2: "Table2", 3: "Table3", 4: "Table4", 5: "Table5"}

T2_ITEMS = [  # canonical item order printed in Table 2
    ("food_total", r"MajorFoodandNon-AlcoholicBever"),
    ("bread_cereals", r"BreadandCereals"),
    ("vegetables", r"Vegetables"),
    ("other_food_products", r"Other-Foodproducts"),
    ("non_alcoholic_beverage", r"Non-AlcoholicBeverage"),
    ("meat", r"Meat"),
    ("nonfood_total", r"MajorNon-FoodComponents"),
    ("housing_water_energy", r"Housing"),
    ("clothing_footwear", r"ClothingandFootwear"),
    ("restaurants_hotels", r"RestaurantsandHotels"),
    ("alcohol_tobacco", r"AlcoholicBeveragesandTobacco"),
    ("furnishings_household", r"Furnishings"),
]


@dataclass
class ParseResult:
    observations: pd.DataFrame
    issues: list[dict] = field(default_factory=list)
    meta: dict = field(default_factory=dict)


def _lines(words: list[Word], tol: float = 3.0) -> list[list[Word]]:
    rows: list[list[Word]] = []
    for w in sorted(words, key=lambda w: (w.y0, w.x0)):
        if rows and abs(rows[-1][0].y0 - w.y0) <= tol:
            rows[-1].append(w)
        else:
            rows.append([w])
    return [sorted(r, key=lambda w: w.x0) for r in rows]


def find_table_page(pages: list[list[Word]], table_no: int) -> int | None:
    cap = TABLE_CAPTIONS[table_no]
    for i, ws in enumerate(pages):
        if re.search(rf"{cap}[:.]", flat_text(ws)):
            return i
    return None


def _month_label_words(ws: list[Word]) -> list[Word]:
    return [w for w in ws if MONTH_RE.match(w.text)]


def _label_column_x(ws: list[Word]) -> float | None:
    xs = [round(w.x0) for w in _month_label_words(ws)]
    if not xs:
        return None
    counts: dict[int, int] = {}
    for x in xs:
        for k in range(x - 3, x + 4):
            counts[k] = counts.get(k, 0) + 1
    return max(counts, key=lambda k: (counts[k], -abs(k - sum(xs) / len(xs))))


def _row_label(w: Word, ws: list[Word]) -> dict:
    """Interpret one month-label word: monthly label or annual (fiscal-year) label."""
    same_line = [v for v in ws if abs(v.y0 - w.y0) <= 3 and v.x0 > w.x0]
    nxt = min(same_line, key=lambda v: v.x0) if same_line else None
    m = MONTH_RE.match(w.text)
    if nxt is not None and nxt.text.upper().startswith("EFY") and not (m.group(2)):
        years = [int(y) for y in re.findall(r"EFY\s*(\d{4})", " ".join(v.text for v in same_line))]
        text = " ".join(v.text for v in [w] + same_line if v.x0 < 260)
        return {"kind": "annual", "y": w.y0, "text": text, "years": years, "word": w}
    year = int(m.group(3)) if m.group(3) else None
    if year is None:  # year printed as a separate token near the label
        cand = [v for v in ws if YEAR_RE.match(v.text) and v.x0 > w.x0 and v.x0 < w.x0 + 120
                and -4 <= v.y0 - w.y0 <= 14]
        if cand and m.group(2):
            year = int(min(cand, key=lambda v: (abs(v.y0 - w.y0), v.x0)).text)
    return {"kind": "monthly", "y": w.y0, "text": w.text, "month": m.group(1), "year": year, "word": w}


def _cluster_columns(tokens: list[Word], gap: float = 40.0) -> list[list[Word]]:
    cols: list[list[Word]] = []
    for t in sorted(tokens, key=lambda t: t.x0):
        if cols and t.x0 - cols[-1][-1].x0 <= gap:
            cols[-1].append(t)
        else:
            cols.append([t])
    return cols


def _assign_monthly_periods(labels: list[dict], issues: list[dict], where: str) -> list[EthiopianPeriod]:
    """Build the sequence of Ethiopian months for the monthly rows of a table.

    The sequence is anchored on the LAST printed label (the reporting month, which always
    carries its EFY year) or, if that has no year, on the first label. Any printed label that
    disagrees with the sequence is recorded as a warning; it is never silently corrected.
    """
    n = len(labels)
    last, first = labels[-1], labels[0]
    if last["year"] is not None:
        end = period_from_label(last["month"], last["year"])
        seq = [shift_period(end, i - (n - 1)) for i in range(n)]
        anchor = "last"
    elif first["year"] is not None:
        start = period_from_label(first["month"], first["year"])
        seq = [shift_period(start, i) for i in range(n)]
        anchor = "first"
    else:
        issues.append(dict(severity="error", code="label_year_missing", where=where,
                           detail="Neither the first nor the last label has an EFY year"))
        raise ValueError("no anchor year")
    for i, (lab, per) in enumerate(zip(labels, seq)):
        if month_name_to_ec_month(lab["month"]) != per.ec_month:
            issues.append(dict(severity="warning", code="label_month_differs_from_sequence", where=where,
                               detail=f"Row {i + 1}: printed month {lab['month']!r} but the sequence "
                                      f"(anchored on {anchor} label) gives {per.ec_label}; period taken from sequence"))
        elif lab["year"] is not None and lab["year"] != per.ec_year:
            issues.append(dict(severity="warning", code="label_year_differs_from_sequence", where=where,
                               detail=f"Row {i + 1}: printed year {lab['year']} but sequence gives {per.ec_year}"))
    return seq


def _table_values(ws: list[Word], y_lo: float, y_hi: float, label_x: float, n_cols: int,
                  where: str, issues: list[dict]) -> list[list[Word]]:
    toks = [w for w in ws if VALUE_RE.match(w.text) and y_lo <= w.y0 <= y_hi and w.x0 > label_x + 60]
    cols = _cluster_columns(toks)
    if len(cols) != n_cols:
        issues.append(dict(severity="error", code="column_count", where=where,
                           detail=f"Expected {n_cols} value columns, found {len(cols)}"))
    return [sorted(c, key=lambda t: t.y0) for c in cols]


def parse_monthly_table(pages, table_no, column_specs, issues, file_name):
    """Generic reader for tables whose rows are month labels (Tables 1, 3, 4, 5).

    column_specs: list of (indicator, measure) for the value columns, left to right.
    Table 1 additionally contains annual rows, returned with period_kind='annual'.
    """
    pi = find_table_page(pages, table_no)
    where = f"{file_name} table {table_no}"
    if pi is None:
        issues.append(dict(severity="error", code="table_not_found", where=where, detail="caption not found"))
        return [], None
    ws = pages[pi]
    lx = _label_column_x(ws)
    labels = sorted((_row_label(w, ws) for w in _month_label_words(ws)
                     if lx is not None and abs(w.x0 - lx) <= 4), key=lambda d: d["y"])
    monthly = [l for l in labels if l["kind"] == "monthly"]
    # Annual (fiscal-year) rows exist only in Table 1 and always print two EFY years ("July EFY2009 - June EFY2010").
    annual = [l for l in labels if l["kind"] == "annual" and table_no == 1 and len(l["years"]) >= 2]
    labels = sorted(annual + monthly, key=lambda d: d["y"])
    if not monthly:
        issues.append(dict(severity="error", code="no_monthly_labels", where=where, detail=""))
        return [], pi
    y_lo, y_hi = min(l["y"] for l in labels) - 14, max(l["y"] for l in labels) + 14
    cols = _table_values(ws, y_lo, y_hi, lx, len(column_specs), where, issues)
    try:
        seq = _assign_monthly_periods(monthly, issues, where)
    except ValueError:
        return [], pi
    out = []
    ann_years = [a["years"][-1] if a["years"] else None for a in annual]
    if any(b is None or (a is not None and b <= a) for a, b in zip(ann_years, ann_years[1:])):
        issues.append(dict(severity="warning", code="annual_label_years_not_increasing", where=where,
                           detail=f"Printed annual labels end in years {ann_years}; values kept with labels as printed"))
    n_expected = len(annual) + len(monthly)
    for ci, (indicator, measure) in enumerate(column_specs):
        col = cols[ci] if ci < len(cols) else []
        if len(col) != n_expected:
            issues.append(dict(severity="error", code="row_count", where=where,
                               detail=f"column {ci}: {len(col)} values for {n_expected} labels"))
            continue
        for ri, (lab, tok) in enumerate(zip(annual + monthly, col)):
            base = dict(table_id=f"T{table_no}", indicator=indicator, item="", page=pi + 1,
                        value=float(tok.text), value_raw=tok.text,
                        x0=round(tok.x0, 1), y0=round(tok.y0, 1), x1=round(tok.x1, 1), y1=round(tok.y1, 1),
                        row_order=ri)
            if lab["kind"] == "annual":
                out.append({**base, "measure": "fy_average_inflation_pct", "period_kind": "annual",
                            "period_printed": lab["text"], "ec_year": lab["years"][-1] if lab["years"] else None,
                            "ec_month": None, "ref_month": None})
            else:
                per = seq[ri - len(annual)]
                out.append({**base, "measure": measure, "period_kind": "monthly",
                            "period_printed": f"{lab['month']} EFY{lab['year']}" if lab["year"] else lab["month"],
                            "ec_year": per.ec_year, "ec_month": per.ec_month, "ref_month": per.ref_month})
    return out, pi


def parse_table2(pages, issues, file_name, bulletin_period: EthiopianPeriod):
    pi = find_table_page(pages, 2)
    where = f"{file_name} table 2"
    if pi is None:
        issues.append(dict(severity="error", code="table_not_found", where=where, detail="caption not found"))
        return []
    ws = pages[pi]
    flat_cap = [w for w in ws if w.text.startswith("Table") or w.text.startswith("Table2")]
    # locate the item labels by their y positions
    lines = _lines([w for w in ws if w.x0 < 250])
    ys = []
    for key, pat in T2_ITEMS:
        hit = None
        for ln in lines:
            text = re.sub(r"\s+", "", "".join(w.text for w in ln))
            if re.match(pat, text, re.I) and (not ys or ln[0].y0 >= ys[-1][1] - 1):
                hit = ln[0].y0
                break
        if hit is None:
            issues.append(dict(severity="error", code="t2_item_missing", where=where, detail=key))
            return []
        ys.append((key, hit))
    y_first, y_last = ys[0][1], ys[-1][1]
    x_label_max = 250
    toks = [w for w in ws if re.match(r"^-?\d+\.\d$", w.text) and y_first - 16 <= w.y0 <= y_last + 20 and w.x0 > x_label_max]
    cols = [sorted(c, key=lambda t: t.y0) for c in _cluster_columns(toks, gap=30)]
    if len(cols) != 3 or any(len(c) != len(T2_ITEMS) for c in cols):
        issues.append(dict(severity="error", code="t2_shape", where=where,
                           detail=f"columns={[len(c) for c in cols]} expected 3x{len(T2_ITEMS)}"))
        return []
    out = []
    for ci, measure in enumerate(["weight_pct", "yoy_inflation_pct", "mom_inflation_pct"]):
        for ri, ((key, _), tok) in enumerate(zip(ys, cols[ci])):
            out.append(dict(table_id="T2", indicator="component", item=key, measure=measure, page=pi + 1,
                            value=float(tok.text), value_raw=tok.text, x0=round(tok.x0, 1), y0=round(tok.y0, 1),
                            x1=round(tok.x1, 1), y1=round(tok.y1, 1), row_order=ri, period_kind="monthly",
                            period_printed=f"{bulletin_period.ec_label} (bulletin month)",
                            ec_year=bulletin_period.ec_year, ec_month=bulletin_period.ec_month,
                            ref_month=bulletin_period.ref_month))
    return out


def parse_text_claims(pages) -> dict:
    """Headline numbers stated in the narrative text, used only to cross-check the tables.

    Wording varies between bulletins (for example 'was 13.2%' or 'rose to the 17.0%'); claims that
    cannot be read are simply left out and reported as an information message by the validator.
    """
    txt = " ".join(w.text for ws in pages[:6] for w in ws)
    txt = re.sub(r"\s*-\s+(?=[a-z])", "", txt)        # undo hyphenation across lines ('De- cember')
    claims = {}
    m = re.search(r"General\s+inflation\s+(?:was|rose\s+to(?:\s+the)?|stood\s+at|fell\s+to|declined\s+to|"
                  r"increased\s+to|decreased\s+to)\s*([\u2013\-\u2212]?\d+\.\d)\s*%", txt)
    if m:
        claims["text_general_yoy"] = float(re.sub("[\u2013\u2212]", "-", m.group(1)))
    m = re.search(r"general\s+inflation\s+rate\s+for\s+\w+\s+EFY\s*-?\s*\d{4}\s+has\s+(increased|decreased)\s+by\s+"
                  r"([\u2013\-\u2212]?\d+\.\d)\s+percent", txt, re.I)
    if m:
        v = abs(float(re.sub("[\u2013\u2212-]", "", m.group(2))))
        claims["text_general_mom"] = -v if m.group(1).lower() == "decreased" or m.group(2)[0] in "\u2013-\u2212" else v
    m = re.search(r"Food\s+and\s+Non-alcoholic\s+Beverages?\s+inflation\s+rate\s+at\s+\w+\s+EFY\s*-?\s*\d{4}\s+showed\s+"
                  r"([\u2013\-\u2212]?\d+\.\d)\s*%", txt, re.I)
    if m:
        claims["text_food_total_yoy"] = float(re.sub("[\u2013\u2212]", "-", m.group(1)))
    return claims


def parse_issue_info(pages) -> dict:
    txt = " ".join(w.text for ws in pages[:2] for w in ws)
    m = re.search(r"Issue\s+No\.?\s*(\d+)\s*/\s*(\d{4})", txt)
    site = re.search(r"www\.[a-z.]*gov\.et", txt)
    return {"issue_no": f"{m.group(1)}/{m.group(2)}" if m else None,
            "website_printed": site.group(0) if site else None,
            "has_tele_footer": "Tele:" in txt}


def parse_bulletin(path: Path) -> ParseResult:
    path = Path(path)
    issues: list[dict] = []
    pages = read_pages(path)
    obs: list[dict] = []

    t1, p1 = parse_monthly_table(pages, 1, [("general", "yoy_inflation_pct"), ("food", "yoy_inflation_pct"),
                                            ("non_food", "yoy_inflation_pct")], issues, path.name)
    t3, _ = parse_monthly_table(pages, 3, [("general", "mom_inflation_pct")], issues, path.name)
    t4, _ = parse_monthly_table(pages, 4, [("general", "ma12_cpi_index"), ("general", "ma12_inflation_pct")], issues, path.name)
    t5, _ = parse_monthly_table(pages, 5, [("food", "ma12_inflation_pct"), ("non_food", "ma12_inflation_pct")], issues, path.name)
    obs += t1 + t3 + t4 + t5

    monthly_t1 = [o for o in t1 if o["period_kind"] == "monthly"]
    bulletin_ref = monthly_t1[-1]["ref_month"] if monthly_t1 else None
    t2 = []
    if monthly_t1:
        from cpi_sa.utils.ethiopian_calendar import make_period
        bp = make_period(monthly_t1[-1]["ec_year"], monthly_t1[-1]["ec_month"])
        t2 = parse_table2(pages, issues, path.name, bp)
    obs += t2

    df = pd.DataFrame(obs)
    info = parse_issue_info(pages)
    claims = parse_text_claims(pages)
    stats = page_text_stats(path)
    meta = dict(file_name=path.name, sha256=sha256_of(path), n_pages=len(pages),
                min_text_chars_per_page=min(stats) if stats else 0,
                needs_ocr=bool(stats and min(stats) < 50),
                bulletin_ref_month=bulletin_ref, **info, **claims)
    if not df.empty:
        df.insert(0, "source_file", path.name)
        df.insert(1, "bulletin_ref_month", bulletin_ref)
    for i in issues:
        i["source_file"] = path.name
    return ParseResult(df, issues, meta)
