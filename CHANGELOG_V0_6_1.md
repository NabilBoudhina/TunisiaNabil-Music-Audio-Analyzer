# TNMAA V0.6.1 — Rhythmic Pattern Lab

- Added a user-configurable rhythmic grid with assumed beats per bar and subdivisions per beat.
- Added normalized onset-grid profiles and an offbeat-onset ratio.
- Added optional comparison against a user-entered reference pattern using cosine similarity and circular phase alignment.
- Added `/api/intelligence/rhythm-pattern` and a trilingual frontend workspace.
- No named Tunisian, Arabic or Maghrebi rhythm labels are inferred; templates must be supplied and documented by the researcher.
- Preserved v0.6.0 analysis methods, API routes and SQLite schema; no database migration required.

## Methodological limits

Meter and subdivision are user assumptions. Beat tracking may choose half-time, double-time or a competing pulse, and the first detected beat is not guaranteed to be the bar downbeat. Similarity scores describe resemblance to the supplied numeric pattern only; they are not probabilities and do not establish a named rhythmic cycle. Expert annotation and listening review remain necessary.
