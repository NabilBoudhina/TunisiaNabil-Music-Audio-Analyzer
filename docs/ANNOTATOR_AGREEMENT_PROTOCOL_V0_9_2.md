# TNMAA Inter-Annotator Agreement Protocol — V0.9.2

## Purpose

Estimate how consistently two human annotators assign instrument labels to the same audio segment. This evaluates annotation consistency; it does not establish ground truth or instrument-recognition performance.

## Matching rule

Two annotations are paired only when they have the same source-recording SHA-256 and identical start/end times after rounding each boundary to 0.01 seconds. Annotations on different excerpts are not compared, even if they come from the same recording.

Each annotator must have one unambiguous label for a matched segment. If one annotator has supplied conflicting labels for the same source/time key, that annotator's vote for that key is excluded and the exclusion is counted. Blank annotator names, missing hashes, blank labels and invalid time ranges are ignored.

## Statistics

For each annotator pair, the system reports:

- Matched segment count.
- Observed agreement: proportion of paired labels that are identical.
- Expected agreement: agreement expected from the two annotators' marginal label frequencies.
- Cohen's kappa: `(observed agreement - expected agreement) / (1 - expected agreement)`.

If expected agreement equals 1, kappa is undefined and is returned as null. Pairs with fewer than 10 matched segments are flagged `insufficient_segments`; the statistic remains visible but should not be treated as stable.

## Label levels

Choose either `instrument_family` for broad source families or `instrument_label` for specific names such as Oud, Ney or Darbuka. Do not mix genre/tradition metadata into instrument agreement.

## Partitioning

Run the analysis separately for `training` and `external_test`. The endpoint never combines the two collections. Do not use external-test agreement results to tune a model.

## Interpretation and limits

Kappa is sensitive to class prevalence and annotator marginal distributions. A high value means annotators agree on the matched sample, not necessarily that their labels are correct. A low value can reflect ambiguous/polyphonic audio, unclear instructions, rare classes or inconsistent label definitions. Resolve disagreements through documented expert adjudication and preserve the original annotations. There is no universal kappa threshold suitable for every musicological dataset; justify any project-specific acceptance rule in the research protocol.
