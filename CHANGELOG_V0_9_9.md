# TNMAA V0.9.9 — Musical Evolution & Trend Analysis

## Added
- Added `/api/benchmarks/{set_id}/evolution` for year-indexed measurement series.
- Added descriptive ordinary-least-squares slope and Pearson r when at least three distinct reference years have actual measurements.
- Experimental tracks are returned as separate points and excluded from reference trend fitting.
- Added long-format `/api/benchmarks/{set_id}/evolution.csv` export.
- Added an interactive metric selector and evolution results panel to the research workspace.
- Updated application version and service-worker cache key.

## Methodological safeguards
- No missing values are imputed or interpolated.
- No trend is estimated from fewer than three distinct reference years.
- A linear trend is descriptive and does not establish causation, influence, copying, or a complete account of musical evolution.
- Frequency-band comparisons require compatible analyzer definitions and settings.

## Validation scope
Automated tests and API checks use controlled synthetic analysis records. They verify calculations and missing-data handling, not the accuracy of measurements on real recordings.
