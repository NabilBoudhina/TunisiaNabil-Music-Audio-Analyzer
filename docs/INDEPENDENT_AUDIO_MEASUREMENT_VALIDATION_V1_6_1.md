# TNMAA V1.6.1 — Independent Audio Measurement Validation Protocol

## Purpose
This protocol validates TNMAA's audio measurements against an independent, reproducible reference implementation. It is separate from the external instrument-classification dataset and separate from YouTube analytics.

## Reference implementation
Use FFmpeg's EBU R128 loudness filter (`ebur128`) as an independent open-source reference for:
- Integrated loudness (I): LUFS
- Loudness Range (LRA): LU
- Sample peak and, when enabled, true peak (dBFS / dBTP)

The reference is a validation instrument only. It is not embedded as a paid dependency and does not replace TNMAA's own analysis engine. Record the exact FFmpeg version and build configuration with each validation run.

## Reproducible command
Run against the exact same audio file supplied to TNMAA, without transcoding or sample-rate conversion:

```bash
ffmpeg -hide_banner -nostats -i "input.wav" -filter_complex "ebur128=peak=true" -f null -
```

Record the final summary values for Integrated loudness, LRA, Sample peak and True peak. If the FFmpeg build does not expose a requested field, mark it unavailable rather than estimating it.

## Test corpus and controls
1. Use the exact same source file for TNMAA and FFmpeg.
2. Preserve native sample rate, channel count, bit depth and file content. Do not normalize, trim, resample or re-encode between runs.
3. Record filename, SHA-256, file format, sample rate, channels, bit depth, duration, TNMAA version and FFmpeg version.
4. Include representative stereo and mono files, quiet and loud material, high transient content, and files with different dynamic ranges.
5. Run each file at least twice to check deterministic/repeatable output.
6. Keep reference outputs and TNMAA outputs as separate columns; never overwrite either measurement.

## Comparison and reporting
For each metric calculate:
- Signed difference: TNMAA minus FFmpeg.
- Absolute difference: absolute value of the signed difference.
- Mean absolute difference and maximum absolute difference across the corpus.
- Number of valid paired measurements and number of unavailable/failed measurements.

Do not impose a universal pass/fail tolerance without first documenting the metric definition, filter version, channel layout, gating behavior and measurement conditions. Investigate differences outside the pre-registered tolerance and preserve raw logs.

## Scope and limitations
- FFmpeg EBU R128 output is an independent reference implementation, not a claim that every TNMAA metric is validated.
- This protocol covers loudness and peak-related measurements only. Spectral, stereo, rhythm, melody, maqam, harmony and arrangement analyses require their own reference datasets, annotated examples or expert review.
- The instrument-classification external test remains a distinct frozen test set. It evaluates generalization of classification baselines and must not be presented as validation of LUFS, LRA or True Peak.
- The external test set must not be used for tuning. If results influence algorithm changes, curate a new untouched test set for the next evaluation.
- Store command output, hashes, versions and comparison tables with each report so the analysis can be reproduced.

## Research integrity
TNMAA results remain the primary application outputs. Independent measurements are used to assess agreement and disclose limitations, not to replace missing measurements or claim certification. No commercial plug-in is required for this protocol.
