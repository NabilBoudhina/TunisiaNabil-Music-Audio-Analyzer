# TNMAA V0.9.6 — Comparative Stem Analysis Dashboard

Built on V0.9.5 without removing existing functionality.

## Added
- Compare two previously analyzed separation jobs for the same stem type.
- Side-by-side saved numeric measurements and B − A differences.
- Includes core loudness, dynamics, spectral, frequency-band and available stem-specific numeric descriptors.
- Provenance includes source filename, separation model, analysis time, source SHA-256 and stem SHA-256.
- CSV export for each comparison.
- UI selectors populated from completed separation jobs; the user must analyze both jobs before comparison.

## Methodological limits
- Comparisons use existing stored results; no values are synthesized or imputed.
- Missing metrics remain blank. The comparison is descriptive, not a quality score or causal explanation.
- Different source duration, arrangement, model/version, bleed and separation artifacts can affect results. Listening review remains necessary.
- No claim of validation on real Demucs-separated recordings is made by this release.
