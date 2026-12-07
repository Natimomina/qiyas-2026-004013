# Machine learning methodology

**No model has been trained on ESS data, and no accuracy, precision or recall is reported.** ML is used only where it adds value.

| Task | Method | Why / why not ML |
|---|---|---|
| Table detection, structure, period assignment, number extraction | Rules and geometry | Rules are exact and explainable here; 21 files verified. ML would add risk without benefit. |
| Document classification | Printed issue year/number | Only two series; a classifier is unnecessary. |
| OCR | Not used | All PDFs have a text layer. Tesseract remains an option for scans. |
| Confidence of extracted values | Rule-based status (flags from validation) | A trained confidence model needs labelled examples, which do not exist yet. Reviewer decisions can create them. |
| Unusual monthly changes | **Robust z-score** and **Isolation Forest** (scikit-learn, unsupervised) | No labels needed. Output is "unusual compared with this series", not "wrong". |

**Input/output.** Input: the monthly month-on-month series (33 values). Output: robust z, isolation score, flags. 
**Evaluation.** There is no ground truth of ESS errors, so the methods are checked only for behaviour on injected spikes in tests (a spike is flagged; a constant series is not). That is a software test, not an accuracy estimate.
**Limitations.** With 33 points and genuine economic shocks, flags often mark real events. The Isolation Forest `contamination` setting forces roughly 10% of points to be flagged regardless of the data, so treat it as a ranking.
**Path to more ML.** Reviewer decisions (approve/correct/reject) accumulate labelled examples; a supervised extraction-confidence model could then be trained and evaluated honestly on held-out bulletins.
