# Data dictionary

Names follow an **internal** convention (`snake_case`, month keys `YYYY-MM`). It is configurable in `config/settings.toml` and is not an ESS standard.

## observations (one row per printed value)

| Column | Meaning |
|---|---|
| obs_id | Stable id built from file, table, indicator, item, measure, row |
| source_file | Original PDF file name |
| bulletin_ref_month | Reporting month of that bulletin (`YYYY-MM`, Gregorian name of the Ethiopian month) |
| table_id | T1..T5 (table number in the bulletin) |
| indicator | general, food, non_food, component |
| item | For T2 only: expenditure group key (for example meat, vegetables) |
| measure | yoy_inflation_pct, mom_inflation_pct, ma12_cpi_index, ma12_inflation_pct, weight_pct, fy_average_inflation_pct |
| period_kind | monthly or annual (fiscal-year average row) |
| period_printed | Label as printed (for example "September EFY2018") |
| ec_year, ec_month | Ethiopian year and month number (1 = Meskerem ... 12 = Nehase) |
| ref_month | `YYYY-MM` of the Gregorian month named in the bulletin |
| value, value_raw | Extracted number and its exact printed text |
| page, x0, y0, x1, y1 | Page (1-based) and bounding box of the value in the PDF |
| row_order | Row position in the PDF table |

## effective_observations (view)

Adds `review_status` (unreviewed, approve, correct, flag, reject), `value_original` (never changed) and `effective_value`
(the corrected value if a reviewer corrected it, otherwise the original). Rejected values are excluded from analysis.

## documents, issues, reviews, adjustment_runs, adjustment_results

* `documents`: file, hash (SHA-256), pages, issue number, series, status, observation count.
* `issues`: validation messages (check_id, severity error/warning/info, expected/observed, detail).
* `reviews`: append-only audit log of reviewer actions.
* `adjustment_runs` / `adjustment_results`: method, settings, suitability, diagnostics, label, and original/adjusted values side by side.

## Consolidated series

`consolidate_latest` keeps one value per (indicator, measure, month) from the most recent bulletin, plus `n_versions`, `v_min`, `v_max` and
`differs_between_bulletins`. "Most recent bulletin wins" is an assumption of this project, not an ESS rule.
