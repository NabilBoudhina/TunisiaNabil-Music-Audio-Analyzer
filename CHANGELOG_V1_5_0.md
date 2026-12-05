# TNMAA V1.5.0 — Music Structure × Audience Retention

## Added
- Researcher-supplied musical section map CSV import with Video ID, section label, start/end seconds and sample type.
- Optional section-level acoustic descriptors: mean LUFS, RMS dBFS, spectral centroid, tempo and energy.
- Temporal alignment of supplied section boundaries with stored audience-retention curve points.
- Trapezoidal time-weighted section retention estimates using linear interpolation at section boundaries.
- Explicit coverage status for sections outside the supplied retention-curve time range.
- Descriptive Pearson correlations between supplied section audio descriptors and aligned section retention, only when at least three matched sections are available.
- CSV template, report endpoint and section-map export.
- Frontend workflow integrated into the existing YouTube retention panel.

## Methodological safeguards
- Section labels, boundaries and acoustic descriptors are researcher-supplied; no automatic music-structure detection or section audio measurement is claimed.
- Correlations are descriptive, section-level and not causal. Small samples are unstable.
- Retention is estimated only within supplied curve coverage; uncovered sections are reported, not imputed.
- Existing V1.4.0 retention analysis and all earlier modules are retained.

## Verification
- Unit and API tests cover parsing, overlap rejection, temporal alignment, coverage exclusions, optional feature correlations and CSV export.
- Synthetic test data verify software behaviour only; they are not evidence about real songs or audience behaviour.
