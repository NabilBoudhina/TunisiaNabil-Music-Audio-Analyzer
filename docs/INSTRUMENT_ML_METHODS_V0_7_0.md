# TNMAA v0.7.0 — Instrument Recognition Research Lab

## Purpose

This release adds dataset-readiness diagnostics and a transparent nearest-centroid baseline evaluation for the manually annotated timbre dataset introduced in v0.6.2. It does **not** ship a pretrained instrument-recognition model and does not claim automatic instrument recognition in real-world mixes.

## Dataset unit and leakage control

- A row in the annotation table represents a human-labelled audio segment.
- The grouping unit for evaluation is the SHA-256 hash of the complete source recording.
- Multiple segments from one source recording are averaged into one recording/class feature vector before splitting.
- All rows with the same source hash are assigned to one side of the holdout; they cannot be split across training and test.
- The current readiness gate requires at least three eligible instrument families and at least three distinct source recordings per family. The holdout must retain at least two training recordings per family and at least one test recording per family.
- `unknown` and `other` labels are excluded from the baseline classification task.

## Features

The baseline uses numeric fields already stored in `feature_json`: summary statistics from RMS, spectral centroid, bandwidth, rolloff, flatness, zero-crossing rate, MFCC and spectral-contrast descriptors, plus numeric harmonic/percussive and envelope descriptors when present. Only dimensions shared by all included rows are used. Features are standardized using training-set statistics only.

## Baseline classifier

A standardized nearest-centroid classifier is fit on recording-level training vectors. Each held-out recording is assigned to the class with the smallest Euclidean distance to its training centroid. The response includes accuracy, macro-F1, per-class precision/recall/F1, a confusion matrix, feature names, and source hashes used on each side.

## Interpretation and limitations

- This is a simple baseline for checking whether the current labelled dataset contains learnable signal, not a production classifier.
- The deterministic single grouped holdout can have high variance. Scientific claims require repeated grouped cross-validation and a genuinely external test collection.
- The method assumes human labels and source-file identities are correct. Mixed ensembles, room acoustics, microphones, effects, playing technique and recording provenance may dominate timbre descriptors.
- A single source hash labelled with multiple families is kept together in one split, but recording-level averaging is performed separately for each family label.
- No probabilities or confidence calibration are produced.
- The evaluation endpoint refuses to run when the dataset does not meet the minimum class/recording gate.

## API

- `GET /api/dataset/instrument-readiness` — class coverage, feature dimensions and blockers.
- `POST /api/dataset/instrument-baseline-evaluation` — leakage-aware grouped holdout baseline evaluation; returns HTTP 409 when data are insufficient.
