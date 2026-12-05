# TNMAA v0.6.2 — Timbre Dataset Lab

## Purpose
This module helps researchers curate a labelled segment dataset for later instrument-family recognition research. It does **not** classify or identify instruments. A human annotator supplies the family and optional instrument label after listening or consulting a score/recording documentation.

## Workflow
1. Select an audio file and a segment of at least 0.5 seconds.
2. Listen to the segment and provide a human-supplied instrument/source-family label.
3. Optionally provide an instrument name, annotator, evidence source and notes.
4. TNMAA extracts acoustic descriptors and stores them with the segment time range and SHA-256 hash of the source file.
5. Export the accumulated annotations to long-format CSV for curation and later model development.

## Stored descriptors
- RMS mean and standard deviation.
- Spectral centroid, bandwidth and 85% rolloff mean and standard deviation.
- Spectral flatness and zero-crossing rate.
- Thirteen MFCC means and standard deviations.
- Spectral contrast band means and standard deviations.
- HPSS harmonic/percussive energy ratios.
- RMS-envelope peak time (attack proxy) and time to -20 dB relative to the envelope peak (decay proxy).

## Label taxonomy
`voice`, `strings_bowed`, `strings_plucked`, `winds_woodwind`, `winds_brass`, `percussion`, `keyboard`, `electronic`, `other`, `unknown`.

## Scientific limitations
- Labels are supplied by the researcher; TNMAA does not verify them.
- Features are affected by room acoustics, microphone, equalization, effects, compression, mastering, overlap and source separation.
- A mixed segment containing several instruments should not be treated as a clean single-instrument example.
- Dataset splits for future machine learning must be grouped by recording/session/source to prevent leakage between train and test sets.
- Report inter-annotator agreement and keep ambiguous examples as `unknown` rather than forcing a label.
- Do not interpret feature distances as instrument probabilities or confidence.
- Use only recordings for which the researcher has appropriate rights and permissions.

## Privacy and storage
The uploaded audio is processed temporarily. TNMAA stores the segment metadata, SHA-256 source-file hash and feature vector, not a copy of the audio file. The local SQLite database remains the storage location.
