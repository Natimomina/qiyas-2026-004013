# Validation methodology

A check can only **flag**. It never changes a value. A flag is not a confirmed error.

| Check | Level | What it tests | Result on the 21 bulletins |
|---|---|---|---|
| filename_vs_content | bulletin | Month in file name equals month at the end of the tables | passes for all 21 |
| table_last_month, row_count | bulletin | Every table ends at the bulletin month; 13 (or 14) rows | passes |
| text_vs_table | bulletin | Narrative sentence (for example "General inflation was 13.2%") equals the table | **1 mismatch**: September 2024 bulletin text says 17.2%, table says 17.5% |
| text_claim_not_found | bulletin | A sentence could not be read (wording varies) | 10 information messages |
| ma_identity | bulletin | MA inflation equals MA index growth over 12 months | passes |
| weights_sum | bulletin | Food + non-food weights = 100 | passes |
| label_month/year_differs_from_sequence | bulletin | Printed month labels match the counted sequence | 7 warnings (typos printed in the bulletins, for example a first label "February" for January) |
| annual_label_years_not_increasing | bulletin | Annual row labels are consecutive | 7 warnings |
| duplicate_file, duplicate_reporting_month, missing_bulletin_month | collection | Duplicates and gaps | none |
| vintage_difference | collection | Same month printed with different values in several bulletins | **14 series-months** differ (largest: non-food year-on-year for May 2024, 18.8 vs 20.0) |
| yoy_mom_identity | series | (1+yoy_t)/(1+yoy_{t-1}) = (1+mom_t)/(1+mom_{t-12}) | **2 months fail by about 2.7 points: November 2024 and October 2025** |

The last identity holds within rounding for the other 19 months, so a single published value is probably wrong in each failing case;
which value, and whether it is a misprint or a different calculation, only ESS can say.

Severity: error = likely unusable; warning = needs a person; info = context. Total on the supplied data: 41 messages, no errors.

## Human review

The review screen shows the value, its PDF page with the value outlined, and rule-based flags. A reviewer may approve, correct, flag or reject.
Actions are appended to `reviews`; the original value stays in `value_original`.
There is no confidence percentage because no trained model exists; the status is rule-based.

## Missing data

Missing months are listed, never filled. No interpolation is performed anywhere.
