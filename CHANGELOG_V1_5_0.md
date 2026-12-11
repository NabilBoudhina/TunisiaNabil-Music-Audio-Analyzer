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


## LRA algorithm correction — validation branch

- Replaced the previous approximate 3-second / 50%-overlap calculation with ungated BS.1770 K-weighted short-term loudness windows.
- Short-term window: 3 seconds; hop: 100 ms (10 Hz).
- Added 1.5 seconds of trailing silence to flush the final short-term window.
- Applied EBU Tech 3342 absolute gate (-70 LUFS), relative gate (-20 LU below the absolute-gated power mean), and nearest-index P10/P95 calculation.
- Output field renamed to `lra_ebu_tech3342_lu` to distinguish it from historical approximate values.
- Added regression tests for the published gating example, silence, non-finite values, percentile selection, 3-second windowing and supported channel layouts.
- This is a validation-branch change. It has not yet been merged into main or deployed. True Peak remains unchanged and is scheduled for the next validation stage.


## True Peak algorithm correction — validation branch

- Replaced the previous 4x default-polyphase estimate with a 16x polyphase FIR interpolation estimate using a Kaiser-windowed low-pass filter.
- Added 128-sample zero padding at both boundaries to reduce interpolation-filter edge effects.
- Output field renamed from `true_peak_dbfs_4x` to `true_peak_dbtp_16x`; the metric is reported in dBTP.
- Added regression tests for intersample peaks, sample-peak comparison, independent stereo-channel measurement and invalid input.
- The implementation follows the ITU-R BS.1770-5 Annex 2 oversampling/interpolation approach and uses a higher oversampling ratio, but it is not a bit-exact implementation of the Annex's illustrative 4-phase FIR coefficient set. It must therefore be described as a high-resolution estimate, not as formal meter certification.
- Tests have been added but have not yet been executed in CI or locally. The branch has not been merged into main or deployed to Render.

- Updated the frontend metric labels and dynamics chart to display the new LRA and True Peak fields, with explicit legacy labels/fallbacks for previously stored analyses.
- Updated benchmark, stem-comparison and advanced-analysis metric selection to include the new fields while retaining historical fields for backward compatibility.
- A local numerical sanity check of the interpolation routine produced a +0.768 dB intersample increase on the designed sinusoid and a +0.057 dB increase on a second sine test. This is a small synthetic check only; the repository pytest suite has not been run.
