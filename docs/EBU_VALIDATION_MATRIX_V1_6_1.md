# TNMAA v1.6.1 — EBU Measurement Validation Matrix

**Status:** validation in progress; this document is a test inventory, not a compliance certificate.

## 1. Scope and reference editions

- EBU Tech 3341 v4 (November 2023): loudness-meter behaviour and minimum true-peak test signals 15–23.
- EBU Tech 3342 v4 (November 2023): Loudness Range (LRA) measurement.
- ITU-R BS.1770-5: K-weighting and true-peak measurement framework.

The EBU minimum-requirements signals are conformance checks with defined tolerances. Passing a subset does not prove complete standards compliance.

## 2. Current automated coverage on the development branch

| Standard | Test cases | Current evidence | Status |
|---|---:|---|---|
| Tech 3342 | Synthetic LRA cases 1–4 | Four generated 48 kHz stereo tone sequences; expected 10, 5, 20 and 15 LU; ±1 LU assertions | Automated tests present |
| Tech 3342 | NLR and WLR programme cases 5–6 | Fixture-driven runner and regression tests added; authentic EBU audio still not supplied/executed | Harness ready; measurements NOT RUN |
| Tech 3341 | Integrated loudness cases 7–8 | The standard separately specifies authentic stereo NLR/WLR programme segments; expected integrated loudness is −23.0 LUFS and 0.0 LU offset for each. No dedicated authentic-fixture measurement has yet been recorded in TNMAA | NOT RUN; add explicit Integrated Loudness fixture validation |
| Tech 3341 | True Peak cases 15–19 | Five generated sine cases; expected −6, −6, −6, −6 and +3 dBTP; asymmetric +0.2/−0.4 dB acceptance interval | Automated tests present; synthetic generation/fade details require review against official signals |
| Tech 3341 | True Peak cases 20–23 | A file-input harness checks stereo/48 kHz WAV metadata, measures supplied files, and rejects duplicate content across the four case slots. EBU states that the minimum-requirements test signals are available as downloadable 48 kHz files; TNMAA has not obtained or measured these official fixtures | Harness only; standards test procedure NOT IMPLEMENTED / NOT VALIDATED |
| Tech 3341/3342 | Official EBU Loudness Test Set v5.0 | Archive contains 70 audio files (87.4 MB); not imported or inspected by TNMAA | Blocked: obtain official archive |

## 3. What the current CI result proves

The current branch-head commit `23d2c40a6d5127fa88877fde00732f28466a74c2` completed GitHub Actions run #49002853845 with **258 passed, 0 failed, 6 warnings** in 20.37 seconds. The source-package workflow #49002853798 also succeeded on the same commit. The six warnings include dependency/API deprecations; they do not represent failed tests. This CI result verifies the automated test suite on that commit, including fixture-input guards and LRA input checks. It does not establish that missing official programme fixtures or Tech 3341 cases 7–8 and 20–23 pass.

The documentation-only commit `75df3aa349f409d8663bb334c913bd3809225f4d` has source-package workflow #49003098224 succeeded; the full test workflow #49003098136 was still in progress at the time of this update.

## 4. Known implementation qualifications

1. TNMAA true peak currently uses 16× `scipy.signal.resample_poly` with a Kaiser-window FIR. This is a high-resolution estimate, not a bit-exact implementation of the illustrative four-phase FIR coefficient set in ITU-R BS.1770-5 Annex 2.
2. LRA short-term loudness uses 3-second windows at 10 Hz, 1.5 seconds of trailing latency padding, the −70 LUFS absolute gate, a −20 LU relative gate and P95−P10.
3. LRA K-weighting now uses the public `pyloudnorm.IIRfilter` API with explicit BS.1770 high-shelf and high-pass parameters. Regression tests lock the 48 kHz coefficients and verify that short-term LRA does not instantiate `Meter` or access its private `_filters`. The package remains pinned to 0.2.0 for reproducibility. The separate `Meter.loudness_range()` public method is not substituted because its `numpy.percentile` interpolation differs from TNMAA's explicitly selected nearest-index percentile rule; the two methods require reference-vector comparison before any algorithm change.
4. Current LRA support explicitly accepts mono/stereo only. Other channel layouts need documented channel mapping and validation before support is advertised.

## 5. Required next validation work

- Obtain and unpack the official EBU Loudness Test Set v5.0 under a locally ignored test-data directory; do not commit the 87.4 MB archive or redistribute it.
- Record archive provenance, extracted filenames, SHA-256 hashes, sample rates and channel layouts.
- Map official Tech 3341/3342 fixtures to their expected measurements and tolerances using the accompanying EBU documentation.
- Add a dedicated Tech 3341 authentic-programme integrated-loudness fixture runner for cases 7–8; validate stereo, record hashes and metadata, measure integrated LUFS and offset from −23.0 LUFS, and report signed error and the ±0.1 LU tolerance. Keep cases NOT RUN until official audio is obtained.
- Obtain the official EBU minimum-requirements test-signal files (Tech 3341 states these are available as downloadable 48 kHz files), identify the four case 20–23 files, and run the existing validator against them. Preserve original bytes and record file names, SHA-256, sample rate, channel count, duration, measured dBTP, signed error and tolerance. Do not substitute locally synthesized candidates for the official fixtures. If the official files cannot be obtained, keep all four cases NOT RUN.
- Supply official NLR/WLR WAVs to `scripts/validate_ebu_lra_programmes.py` and publish per-case measured value, expected value, signed error, tolerance, PASS/FAIL or NOT RUN.
- Run the same original research corpus through TNMAA and an independent reference tool with native sample rates and source hashes preserved.
- Re-run the full CI suite after each code change.

## 6. Reporting rules

- Missing official audio is **NOT RUN**, never PASS.
- Synthetic signals are labelled **synthetic** and are not described as official recorded fixtures.
- A passing minimum test suite is not described as certification or complete compliance.
- Never silently replace a missing measurement with a historical value, estimate, or result from another implementation.
- Keep application measurements, independent-reference measurements and their differences in separate fields.

## 7. Official references

- EBU Tech 3341 v4: https://tech.ebu.ch/files/live/sites/tech/files/shared/tech/tech3341.pdf
- EBU Tech 3342 v4: https://tech.ebu.ch/files/live/sites/tech/files/shared/tech/tech3342.pdf
- EBU Loudness Test Set v5.0: https://tech.ebu.ch/publications/ebu_loudness_test_set
