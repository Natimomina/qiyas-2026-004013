# Presentation outline for ESS supervisors (about 10 minutes)

1. **Problem:** CPI bulletins are PDFs; building a history by hand is slow and hard to audit.
2. **What was built:** offline pipeline: PDF -> traceable values -> validation -> dashboard (live demo: Overview, then click a value to see the PDF page highlighted).
3. **Data:** 21 bulletins, 3,419 values, 33 months, no gaps in bulletin months.
4. **Ethiopian calendar:** the label rule and tested conversion; ask ESS to confirm the interpretation.
5. **Data-quality findings** (for ESS to resolve): 2 contradictions between published month-on-month and year-on-year rates (November 2024, October 2025), 14 differences between bulletins, 1 text/table mismatch.
6. **Seasonal adjustment, honestly:** supplied bulletins contain rates, not index levels, and 33 months; the system refuses and explains. Show the synthetic demonstration (clearly labelled) to prove the method works.
7. **What is needed:** older bulletins with monthly index levels (36 months minimum, 60+ preferred), correct values for the disputed months, base-change guidance, approval of X-13 as the method.
8. **Next steps and timeline.**
