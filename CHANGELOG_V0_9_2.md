# TNMAA V0.9.2 — Inter-Annotator Reliability

## Added

- Pairwise inter-annotator agreement analysis for training and external-test partitions, kept strictly separate.
- Cohen's kappa and observed agreement for nominal instrument-family or specific instrument-label annotations.
- Exact segment matching by source SHA-256 and start/end times rounded to 0.01 seconds.
- Ambiguous duplicate votes by the same annotator on the same segment are excluded and counted rather than silently resolved.
- Results flag pairs with fewer than 10 matched segments and identify cases where kappa is undefined.
- Arabic, French and English UI control and result summaries.
- API endpoint: `GET /api/dataset/annotator-agreement?partition=training|external_test&label_field=instrument_family|instrument_label`.

## Methodological safeguards

- Agreement is computed on the same source recording and same time window; merely annotating the same instrument family elsewhere in a recording does not count as a match.
- Training and external-test annotations are never pooled.
- Cohen's kappa is reported as a descriptive chance-corrected statistic, not as proof that labels are correct or that a classifier is accurate.
- Small samples, class imbalance, polyphony and ambiguous source identity can affect interpretation. No universal acceptance threshold is imposed.
- Existing labels, features, evaluation runs and music analyses are retained.
