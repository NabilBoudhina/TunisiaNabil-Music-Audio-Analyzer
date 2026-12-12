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
| Tech 3341 | Integrated loudness cases 7–8 | New fixture runner uses the Integrated Loudness meter, checks stereo/48 kHz, records SHA-256 and metadata, reports integrated LUFS and offset from −23 LUFS against ±0.1 LUFS tolerance. Synthetic unit tests cover pass/fail and invalid inputs; official audio is not supplied | Harness + regression tests added; authentic measurements NOT RUN |
| Tech 3341 | True Peak cases 15–19 | Five generated sine cases; expected −6, −6, −6, −6 and +3 dBTP; asymmetric +0.2/−0.4 dB acceptance interval | Automated tests present; synthetic generation/fade details require review against official signals |
| Tech 3341 | True Peak cases 20–23 | A file-input harness checks stereo/48 kHz WAV metadata, measures supplied files, rejects duplicate content across the four case slots, and rejects unsupported case identifiers. Per Tech 3341 v4, each case combines a 0.50 FFS stereo sine at fs/6 with a single phase-continuous period of a 1.00 FFS sine at fs/4, synthesized at 4×fs, low-pass anti-alias filtered, then downsampled with offsets 0, 1, 2, and 3 samples at 4×fs. Expected maximum true peak is 0.0 dBTP with +0.2/−0.4 dB tolerance. TNMAA has not obtained or measured these official fixtures | Harness only; standards test procedure NOT VALIDATED |
| Tech 3341/3342 | Official EBU Loudness Test Set v5.0 | Archive contains 70 audio files (87.4 MB); not imported or inspected by TNMAA | Blocked: obtain official archive |



**Safety note:** EBU Tech 3341 warns that test signals 15–23 are very loud and should not be listened to at normal playback levels. Validation should be performed by file analysis, not auditioning at normal monitor volume.

## 3. What the current CI result proves

For development-branch commit `12d0886256786684bf0d6f93718daebdc6fc6940`, GitHub Actions TNMAA tests run **#397** completed successfully: **265 passed, 0 failed, 6 warnings** in 31.24 seconds. The TNMAA v1.6.1 source-package workflow **#161** also completed with **success** on the same commit. These results verify automated tests and package creation for this commit; they do not validate measurements against official EBU programme audio or certify standards compliance.

## 4. Known implementation qualifications

1. TNMAA true peak currently uses 16× `scipy.signal.resample_poly` with a Kaiser-window FIR. This is a high-resolution estimate, not a bit-exact implementation of the illustrative four-phase FIR coefficient set in ITU-R BS.1770-5 Annex 2.
2. LRA short-term loudness uses 3-second windows at 10 Hz, 1.5 seconds of trailing latency padding, the −70 LUFS absolute gate, a −20 LU relative gate and P95−P10.
3. LRA K-weighting now uses the public `pyloudnorm.IIRfilter` API with explicit BS.1770 high-shelf and high-pass parameters. Regression tests lock the 48 kHz coefficients and verify that short-term LRA does not instantiate `Meter` or access its private `_filters`. The package remains pinned to 0.2.0 for reproducibility. The separate `Meter.loudness_range()` public method is not substituted because its `numpy.percentile` interpolation differs from TNMAA's explicitly selected nearest-index percentile rule; the two methods require reference-vector comparison before any algorithm change.
4. Current LRA support explicitly accepts mono/stereo only. Other channel layouts need documented channel mapping and validation before support is advertised.
5. The new Tech 3341 programme runner calls the public `pyloudnorm.Meter.integrated_loudness()` method. Its regression tests use a controlled test double for expected pass/fail behaviour; they are not evidence of agreement with the official programme recordings.

## 5. Required next validation work

- Obtain and unpack the official EBU Loudness Test Set v5.0 under a locally ignored test-data directory; do not commit the 87.4 MB archive or redistribute it.
- Record archive provenance, extracted filenames, SHA-256 hashes, sample rates and channel layouts.
- Map official Tech 3341/3342 fixtures to their expected measurements and tolerances using the accompanying EBU documentation.
- Supply authentic NLR/WLR programme WAVs to `scripts/validate_ebu_integrated_programmes.py` for Tech 3341 cases 7–8 and `scripts/validate_ebu_lra_programmes.py` for Tech 3342 cases 5–6. Publish per-case measured value, expected value, signed error, tolerance and PASS/FAIL or NOT RUN.
- Obtain the official EBU minimum-requirements test-signal files, identify the four case 20–23 files, and run the existing validator against them. Preserve original bytes and record file names, SHA-256, sample rate, channel count, duration, measured dBTP, signed error and tolerance. Do not substitute locally synthesized candidates for official fixtures. If the official files cannot be obtained, keep all four cases NOT RUN.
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
