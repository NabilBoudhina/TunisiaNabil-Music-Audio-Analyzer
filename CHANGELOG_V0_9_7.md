# TNMAA V0.9.7 — Musical Reference Benchmark Dashboard

## Added
- Benchmark report endpoint for the existing 2020–2025 Tunisian song benchmark set.
- Reference descriptive statistics (N, mean, sample standard deviation, min, max) for linked reference analyses.
- Experimental-track deviation from the linked-reference mean and optional z-score when at least two reference measurements and non-zero sample SD exist.
- Long-format CSV export containing per-track measurements and experimental deviations.
- Frontend report action showing linked/unlinked track coverage, reference summary, and experimental deviations.
- Additional descriptors when present in saved analyses: frequency-band energy, chroma entropy/stability, onset density, beat interval CV.

## Methodological safeguards
- No audio values are created for unlinked benchmark tracks.
- No missing measurements are imputed.
- Only tracks marked `reference` contribute to reference means and sample standard deviations.
- Experimental deviation is descriptive; it does not establish stylistic influence, copying, quality, or causation.
- Existing analysis JSON and historical records are preserved.

## Validation
- Backend tests include linked/unlinked track handling, descriptive statistics, z-score calculation, and CSV export.
- Synthetic test records validate API logic only; they are not claims about actual song measurements.
