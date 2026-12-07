# Extraction methodology

## Inspection results

* All 21 PDFs have a selectable text layer on every page, so **OCR is not needed** (Tesseract is optional and unused).
* Each bulletin has 12-13 pages. Tables are located by their printed caption rather than a fixed page number, so a layout shift does not break extraction.
* Numbers are intact as words but the PDFs have no ruled cell structure that built-in table finders can use.

## Options compared (same pages, Table 1 of an EFY2017 and an EFY2018 bulletin; 63 values expected)

| Tool | Clean 1-decimal values recovered | Notes |
|---|---|---|
| PyMuPDF `find_tables` | 0 / 63 | Splits numbers into fragments (for example "14 4" and "."). |
| pdfplumber `extract_tables` | 59-60 / 63 | Good, a few cells missed. |
| Camelot (stream) | 63 / 63 | Good on this table. Not tested on the other four tables or every file. |
| Word-position reader (this project) | 63 / 63 and all five tables in all 21 files | Gives coordinates and verifies row periods. |

**Decision:** read words with PyMuPDF and rebuild tables from positions. Camelot is a credible alternative; the chosen approach adds
per-value bounding boxes (needed for the PDF highlight in the review screen) and period verification. pdfplumber/Camelot are optional cross-checks.

## How the reader works

1. Find each table's page by its caption ("Table 1:" and so on).
2. Month labels are the words at the label column. A word followed by "EFY" years is an annual row; others are monthly rows.
3. Values are words that match exactly one decimal (for example `13.2`, `-2.0`); stray digits in captions are ignored. Value columns are found by clustering x positions.
4. Values are paired with labels **by row order** (value rows are vertically offset from their labels in these PDFs).
5. The period of each row is derived from the **last printed label** (the reporting month, which always carries its EFY year), counting back. Every printed label that disagrees is recorded as a warning; nothing is silently corrected.
6. Counts are verified (13 rows, 3/2/1 columns, 12 items x 3 measures in Table 2). A mismatch is an error, not a guess.

## Ethiopian calendar

ESS prints Gregorian month names beside Ethiopian year numbers: the year number changes at **September**, not January (September EFY2017 is followed by ... August EFY2017 then September EFY2018). The system therefore reads
"September EFY2018" as **Meskerem 2018**, which begins on 11 September 2025.
Mapping: Meskerem..Tahsas (September-December) fall in Gregorian year = EC year + 7; Tir..Nehase (January-August) in EC year + 8.
Conversion uses a plain-Python implementation of the standard Julian-Day-Number algorithm (no third-party calendar package) and is tested against known New Year dates (12 Sep 2023, 11 Sep 2024, 11 Sep 2025, 12 Sep 2027) and the base month (Tahsas 2009 = December 2016).
Pagume (the 13th month) has no CPI observation. **Assumption to confirm with ESS:** each printed month name denotes the Ethiopian month starting in that Gregorian month.

## Provenance

Each value stores file, page, table, printed label, raw text and bounding box. The review screen draws the box on the original page.
Annual rows are labelled as printed ("July EFY2009 - June EFY2010"); seven bulletins print some of these year labels incorrectly (for example two rows ending EFY2017), which is flagged.
