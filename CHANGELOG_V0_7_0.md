# TNMAA v0.7.0 — Instrument Recognition Research Lab

- Added a dataset-readiness endpoint showing annotation counts, usable recording/class pairs, feature dimensions and class coverage.
- Added minimum data gates based on distinct source recording hashes rather than segment counts.
- Added recording-level aggregation and deterministic grouped holdout evaluation.
- Added a transparent standardized nearest-centroid baseline with accuracy, macro-F1, per-class metrics and confusion matrix.
- Added a trilingual interface panel for readiness checks and baseline evaluation.
- Added methodological documentation and explicit limitations; no pretrained or production instrument recognizer is claimed.
- Retained the v0.6.2 timbre annotation workflow and prior analysis, musicology, rhythm, statistics, project, report and export modules.
- Retained the existing SQLite schema; no destructive database migration was introduced.
