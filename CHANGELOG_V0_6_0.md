# TNMAA V0.6.0 — Intelligent Music Analysis

- Added exploratory harmony candidates from harmonic CQT chroma and major/minor triad templates.
- Added rhythm intelligence descriptors based on onset timing, inter-onset intervals and beat phase.
- Added windowed timbre descriptors (spectral centroid, rolloff, flatness, zero-crossing rate and MFCC).
- Added rule-based ornamentation candidate screening on isolated monophonic stems.
- Added `/api/intelligence/analyze` and `/api/intelligence/ornamentation` endpoints.
- Added an Arabic/French/English frontend workspace for the new tools.
- Added scientific method documentation and unit tests.
- Preserved the previous API surface and SQLite schema; no database migration required.
- Validation in the build environment: Python compile, JavaScript syntax, 23 unit tests, route registration, and synthetic-audio smoke test.

## Limitations
No trained instrument classifier or validated Tunisian/Maghrebi rhythmic-cycle classifier is included. Chord, rhythm and ornament outputs are exploratory candidates and require musical review.
