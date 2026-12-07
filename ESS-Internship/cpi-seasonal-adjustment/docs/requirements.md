# Requirements (from the project brief and the additional information)

* Use ONLY official ESS CPI bulletin PDFs supplied by the owner; no invented, interpolated or silently modified values; keep originals; trace every value to file, page, table and period.
* Handle Ethiopian-calendar labels explicitly with a tested conversion.
* Offline operation after installation (Windows 11, Python 3.12, Anaconda, VS Code, Git).
* Modular code, logging, error handling, tests, README, `.gitignore`, documentation per phase.
* Validate data; identify missing, duplicate and inconsistent values; human review with audit trail.
* Seasonal adjustment only where defensible; X-13ARIMA-SEATS treated as a candidate; diagnostics shown; original and adjusted series kept separate; experimental outputs labelled.
* If the data cannot support a method, say so and use the most defensible alternative; synthetic demonstration data only if clearly identified and never mixed with ESS data.
* Modern dashboard with the pages: overview, documents, extraction, validation, CPI analysis, seasonal adjustment, reports, documentation.
* Internal naming conventions, configurable, not presented as ESS standards.
