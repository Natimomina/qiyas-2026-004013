# Data inventory

Source: 21 official ESS CPI bulletins supplied by the project owner (PDF). No other data source is used.
Files were renamed by the owner to include the publication month; they are stored unchanged in `data/raw/ess_bulletins/`.

| Reporting month (Gregorian name) | Issue | Publication series | Pages | File |
|---|---|---|---|---|
| 2024-09 | 15/2017 | EFY2017 series | 12 | `1.Inflation-Report-Sep-EFY-2017-final.pdf` |
| 2024-10 | 16/2017 | EFY2017 series | 12 | `1.Inflation Report Oct, EFY 2017 final.pdf` |
| 2024-11 | 17/2017 | EFY2017 series | 12 | `1.Inflation Report Nov, EFY 2017 final.pdf` |
| 2024-12 | 18/2017 | EFY2017 series | 12 | `1.inflation-report-dec-efy-2017-final.pdf` |
| 2025-01 | 19/2017 | EFY2017 series | 12 | `1.inflation-report-jan-efy-2017-final.pdf` |
| 2025-02 | 20/2017 | EFY2017 series | 12 | `1.inflation-report-feb-efy2017-1-final.pdf` |
| 2025-03 | 21/2017 | EFY2017 series | 12 | `1.Inflation Report Mar, EFY 2017 final.pdf` |
| 2025-04 | 22/2017 | EFY2017 series | 12 | `1.inflation-report-apr-efy-2017-final.pdf` |
| 2025-05 | 23/2017 | EFY2017 series | 13 | `1.inflation-report-may-efy-2017-final.pdf` |
| 2025-06 | 24/2017 | EFY2017 series | 13 | `Inflation Report June 2017 final.pdf` |
| 2025-07 | 25/2017 | EFY2017 series | 13 | `1.inflation-report-july-efy-2017-final.pdf` |
| 2025-08 | 26/2017 | EFY2017 series | 13 | `1.inflation-report-aug-efy-2017-final.pdf` |
| 2025-09 | 27/2018 | EFY2018 series | 13 | `1.inflation-report-sept-efy-2018-final.pdf` |
| 2025-10 | 28/2018 | EFY2018 series | 13 | `1.inflation-report-oct-efy-2018-final.pdf` |
| 2025-11 | 29/2018 | EFY2018 series | 13 | `1.inflation-report-nov-efy-2018-final.pdf` |
| 2025-12 | 30/2018 | EFY2018 series | 13 | `1.inflation-report-dec-efy-2018-final.pdf` |
| 2026-01 | 31/2018 | EFY2018 series | 13 | `1.inflation-report-jan-efy-2018-final.pdf` |
| 2026-02 | 32/2018 | EFY2018 series | 13 | `1.inflation-report-feb-efy-2018-final.pdf` |
| 2026-03 | 33/2018 | EFY2018 series | 13 | `1.inflation-report-march-efy-2018-final.pdf` |
| 2026-04 | 34/2018 | EFY2018 series | 13 | `1.inflation-report-april-efy-2018-final.pdf` |
| 2026-05 | 35/2018 | EFY2018 series | 13 | `1.inflation-report-may-efy-2018-final.pdf` |

## Coverage

* Consecutive monthly bulletins, **September 2024 (Meskerem EFY2017) to May 2026 (Ginbot EFY2018)**: no bulletin month is missing.
* Each bulletin holds 13 months of data, so the combined tables cover **33 months: September 2023 to May 2026**, with no gaps in any series.
* Bulletins older than September 2024 were not supplied. The owner could not find CPI bulletins older than 2021.
* Month labels use Gregorian month names with Ethiopian year numbers (for example "September EFY2018"); see `extraction_methodology.md`.

## What each bulletin contains

| Table | Content | Rows | Measures |
|---|---|---|---|
| 1 | General, food and non-food inflation | 13 months + 7-8 fiscal-year (July-June) average rows | year-on-year % |
| 2 | 12 CPI items (food, non-food and their main groups) for the bulletin month | 12 items | weight %, year-on-year %, month-on-month % |
| 3 | General month-to-month inflation | 13 (two bulletins print 14) | month-on-month % |
| 4 | 12-month moving average of overall CPI | 13 | index level of the moving average, inflation % |
| 5 | 12-month moving average, food and non-food | 13 | inflation % |

**Not in these bulletins:** monthly CPI index levels, regional CPI, index levels by expenditure group.
Figures 1-3 are images, so chart data are not extracted.

## Extracted totals

3,419 values: Table 1 = 1,296; Table 2 = 756; Table 3 = 275; Table 4 = 546; Table 5 = 546.
