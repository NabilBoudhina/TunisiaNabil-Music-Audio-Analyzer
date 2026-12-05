# Reference Benchmark Protocol — TNMAA V0.9.7

## Purpose
Provide a reproducible comparison view for the seeded Tunisian song benchmark (2020–2025), using only audio analyses explicitly linked by the researcher.

## Data flow
1. Import and analyze an actual audio file through TNMAA.
2. In the benchmark manager, link the saved analysis to the corresponding year/title.
3. Request `/api/benchmarks/{set_id}/report` or export `/api/benchmarks/{set_id}/report.csv`.
4. Review linked coverage before interpreting any summary.

## Metrics
The report reads saved full-track measurements where available: integrated LUFS, approximate LRA, sample/true peak estimates, RMS, crest factor, spectral centroid, bandwidth, rolloff, flatness, estimated tempo, stereo descriptors, frequency-band energy percentages, and selected advanced chroma/rhythm descriptors.

## Statistics
For each metric, the reference subset is the linked tracks whose role is `reference`. The report returns N, arithmetic mean, sample standard deviation (when N >= 2), minimum, and maximum. For each linked `experimental` track, it returns its raw value, difference from the reference mean, and z-score only if the reference sample standard deviation is defined and positive.

## Missingness and limitations
Unlinked tracks remain explicitly unmeasured. Metrics absent from an analysis are omitted; no imputation or normalization is applied. Differences and z-scores are descriptive, sensitive to reference-set size and composition, and are not evidence of influence, copying, causality, or quality. LUFS/true-peak and spectral descriptors depend on the analyzed file/master. Approximate LRA and estimated tempo require cautious interpretation and listening verification.
