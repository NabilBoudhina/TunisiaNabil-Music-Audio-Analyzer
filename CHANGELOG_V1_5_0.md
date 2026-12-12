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
- This is a validation-branch change. It has not yet been merged into main or deployed. The four published synthetic LRA minimum-requirement cases pass within ±1 LU. The two authentic programme cases (NLR/WLR) remain unverified until the official audio files are available.


## True Peak algorithm correction — validation branch

- Replaced the previous 4x default-polyphase estimate with a 16x polyphase FIR interpolation estimate using a Kaiser-windowed low-pass filter.
- Added 128-sample zero padding at both boundaries to reduce interpolation-filter edge effects.
- Output field renamed from `true_peak_dbfs_4x` to `true_peak_dbtp_16x`; the metric is reported in dBTP.
- Added regression tests for intersample peaks, sample-peak comparison, independent stereo-channel measurement and invalid input.
- The implementation follows the ITU-R BS.1770-5 Annex 2 oversampling/interpolation approach and uses a higher oversampling ratio, but it is not a bit-exact implementation of the Annex's illustrative 4-phase FIR coefficient set. It must therefore be described as a high-resolution estimate, not as formal meter certification.
- CI verification on 11 December 2026: the full repository test suite passed (123 passed, 0 failed, 5 warnings) on the validation branch. This includes the four synthetic EBU Tech 3342 tone cases and True Peak unit tests. The branch has not been merged into main or deployed to Render.

- Updated the frontend metric labels and dynamics chart to display the new LRA and True Peak fields, with explicit legacy labels/fallbacks for previously stored analyses.
- Updated benchmark, stem-comparison and advanced-analysis metric selection to include the new fields while retaining historical fields for backward compatibility.
- Synthetic True Peak tests pass in CI, including an inter-sample peak case and independent stereo-channel measurement. These tests are software regression checks, not a comparison against the official ITU/EBU reference vectors.


### True Peak validation update — 11 December 2026

- Added five synthetic regression tests corresponding to EBU Tech 3341:2023 minimum-requirement cases 15–19 (48 kHz stereo sine signals at the specified normalized frequencies, amplitudes and phases).
- Each test checks the published acceptance interval (+0.2/−0.4 dB around the expected maximum true-peak level).
- CI passed after this addition: 123 passed, 0 failed, 5 warnings.
- Cases 20–23 remain pending. They require synthesizing the composite signal at 4× the target sample rate, low-pass anti-alias filtering, and downsampling with each of the four specified phase offsets (0–3 samples at 4× rate). These are not represented by the five new sine-wave tests.
- No official EBU audio test set was downloaded or measured in this run. Passing the synthetic regression tests does not establish full EBU/ITU compliance.


### Cases 20–23: reference-signal handling decision — 11 December 2026

The official EBU Tech 3341:2023 Table 1 defines cases 20–23 as one composite signal synthesized at 4 × the target sample rate, low-pass anti-alias filtered, then downsampled with offsets 0, 1, 2, and 3 samples at the 4 × rate. The expected maximum true-peak level is 0.0 dBTP with a tolerance of +0.2/−0.4 dBTP for each case.

These four cases are not ordinary sine-wave cases. A hand-written approximation that chooses its own transient phase, filter design, fade, or downsampling alignment could create a different test signal and produce a misleading pass/fail result. Therefore TNMAA will not label a locally improvised signal as an official EBU case.

Validation status:
- Cases 15–19: synthetic regression tests are implemented; CI passed.
- Cases 20–23: specification reviewed; official/reference signal generation or EBU test-set fixtures are still required before claiming the cases have been executed.
- The EBU document states that the total measurement error includes both pass-band ripple in the upsampling filter and true-peak under-read. Passing only the five sine tests is not sufficient to claim EBU minimum-requirement compliance.

Official reference: EBU Tech 3341:2023, Table 1, cases 20–23 and section 2.6 (True peak measurement): https://tech.ebu.ch/docs/tech/tech3341.pdf
Official EBU Loudness Test Set: https://tech.ebu.ch/publications/ebu_loudness_test_set
