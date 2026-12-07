"""Downloadable outputs: CSV, Excel and PDF."""
from __future__ import annotations

import io
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

INTERNAL_NOTE = "Experimental analysis. Not official ESS statistics. Naming conventions are internal, not ESS standards."


def datasets_to_excel(sheets: dict[str, pd.DataFrame]) -> bytes:
    """Return an .xlsx file (as bytes) with one sheet per DataFrame and a README sheet."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        readme = pd.DataFrame({"README": [
            "CPI Seasonal Adjustment project: export", f"Created: {datetime.now():%Y-%m-%d %H:%M}",
            "Source: official ESS CPI bulletins supplied by the user (PDF). Values are as printed unless a reviewer correction is recorded.",
            "Original extracted values are kept in the column value_original; corrections appear in effective_value.",
            INTERNAL_NOTE]})
        readme.to_excel(xw, sheet_name="README", index=False)
        for name, df in sheets.items():
            df.to_excel(xw, sheet_name=name[:31], index=False)
        for ws in xw.book.worksheets:
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = min(60, max(10, max(len(str(c.value or "")) for c in col[:50]) + 2))
            ws.freeze_panes = "A2"
    return buf.getvalue()


def _chart_png(series: dict[str, pd.Series], title: str, ylabel: str) -> bytes:
    fig, ax = plt.subplots(figsize=(7.2, 3.0), dpi=160)
    for name, s in series.items():
        ax.plot([p.to_timestamp() for p in s.index], s.to_numpy(), marker="o", ms=3, lw=1.6, label=name)
    ax.set_title(title, fontsize=10, loc="left")
    ax.set_ylabel(ylabel, fontsize=8)
    ax.tick_params(labelsize=7)
    ax.grid(axis="y", color="#DDD", lw=0.6)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    b = io.BytesIO()
    fig.savefig(b, format="png")
    plt.close(fig)
    return b.getvalue()


def build_pdf_report(*, documents: pd.DataFrame, consolidated: pd.DataFrame, issues: pd.DataFrame,
                     suitability: list[dict], adjustment_summary: str, series_for_chart: dict[str, pd.Series] | None = None) -> bytes:
    """A short PDF with methodology, sources, period, validation summary and suitability decisions."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                            title="CPI analysis report")
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Heading1"], textColor=colors.HexColor("#0F4C5C"), fontSize=18)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=colors.HexColor("#0F4C5C"), fontSize=12, spaceBefore=10)
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.5, leading=13)
    warn = ParagraphStyle("w", parent=body, backColor=colors.HexColor("#FFF4D6"), borderPadding=6, spaceAfter=8)
    S = []
    S += [Paragraph("CPI Analysis Report", h1), Paragraph(INTERNAL_NOTE, warn)]
    months = sorted(consolidated.ref_month.unique()) if not consolidated.empty else []
    period = f"{months[0]} to {months[-1]} ({len(months)} months)" if months else "no data"
    S += [Paragraph(f"<b>Processing date:</b> {datetime.now():%d %B %Y %H:%M}", body),
          Paragraph(f"<b>Reporting period covered:</b> {period}", body),
          Paragraph(f"<b>Source documents:</b> {len(documents)} official ESS CPI bulletins (PDF), listed below.", body)]
    S += [Paragraph("Methodology", h2),
          Paragraph("Text and table values were read from the PDFs by word position (PyMuPDF). Every value keeps its source file, page, table, "
                    "and coordinates. Ethiopian-calendar labels (for example 'September EFY2018') were converted to Ethiopian months and their "
                    "Gregorian equivalents. Validation checks flag possible problems but never change values. Where a month appears in several "
                    "bulletins, the most recent bulletin is used and differences are reported.", body)]
    if series_for_chart:
        S += [Spacer(1, 6), Image(io.BytesIO(_chart_png(series_for_chart, "Published inflation rates (from ESS bulletins)", "%")), width=16.5 * cm, height=6.9 * cm)]
    S += [Paragraph("Validation summary", h2)]
    if issues.empty:
        S += [Paragraph("No validation issues recorded.", body)]
    else:
        t = issues.groupby(["severity", "check_id"]).size().reset_index(name="count")
        S += [_table([["Severity", "Check", "Count"]] + t.values.tolist(), [3 * cm, 9 * cm, 2.5 * cm])]
    S += [Paragraph("Seasonal adjustment suitability", h2), Paragraph(adjustment_summary, body)]
    if suitability:
        rows = [["Series", "Type", "Observations", "Decision"]] + [[s["series_key"], s["kind"], str(s["n_obs"]), s["decision"]] for s in suitability]
        S += [_table(rows, [5.5 * cm, 4 * cm, 3 * cm, 4 * cm])]
        for s in suitability[:3]:
            if s["reasons"]:
                S += [Paragraph(f"<b>{s['series_key']}:</b> {s['reasons'][0]}", body)]
    S += [PageBreak(), Paragraph("Source documents", h2)]
    rows = [["File", "Reporting month", "Pages", "Layout"]] + [[r.file_name[:48], str(r.bulletin_ref_month), str(r.n_pages), str(r.layout_family)] for r in documents.itertuples()]
    S += [_table(rows, [8 * cm, 3 * cm, 1.8 * cm, 3.7 * cm])]
    S += [Paragraph("Limitations", h2),
          Paragraph("Results depend on the bulletins supplied. Bulletins from EFY2017 and EFY2018 print rates and a 12-month moving-average index, not "
                    "monthly index levels, so seasonal adjustment of ESS data is not currently possible. Flags from validation and anomaly "
                    "detection are not confirmed errors.", body)]
    doc.build(S)
    return buf.getvalue()


def _table(rows, widths):
    t = Table(rows, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F4C5C")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                           ("FONTSIZE", (0, 0), (-1, -1), 8), ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#BFC9C4")),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F6F4")]), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return t
