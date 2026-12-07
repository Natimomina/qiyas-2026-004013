# Project overview

The system turns ESS CPI bulletin PDFs into a traceable, validated historical dataset and tests whether seasonal adjustment is possible.
Flow: **upload PDF -> read words and positions -> rebuild tables -> convert Ethiopian-calendar labels -> validate -> human review -> consolidate months across bulletins -> analyse -> suitability gate -> (if allowed) X-13/STL -> reports.**

Everything is local and offline. Results are experimental and are not official ESS statistics.
Key outcome with the supplied data: extraction and validation are complete and reliable; seasonal adjustment of ESS data is **not** possible yet and the system explains why.
