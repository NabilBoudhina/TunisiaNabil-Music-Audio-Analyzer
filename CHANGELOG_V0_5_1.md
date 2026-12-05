# TNMAA v0.5.1 — Melodic Contour & Windowed Modal Research

## Added
- Phrase-level musicology endpoint: `POST /api/musicology/phrase-analysis`.
- Reuses the isolated-stem pYIN contour from the Vocal Melody Lab.
- Builds overlapping, voiced-probability-weighted 24-bin quarter-tone pitch-class profiles.
- Ranks simplified maqam-template candidates independently in each time window.
- Reports adjacent-window candidate profile shifts as hypotheses, not confirmed modulation.
- Adds a trilingual-compatible UI action in the Vocal Melody Lab to display window candidates and possible profile shifts.

## Scientific safeguards
- Requires an isolated, predominantly monophonic vocal/lead stem.
- No claim of automatic jins recognition or verified maqam modulation.
- Windowed changes can reflect phrase content, tracking errors, limited voiced notes, ornamentation or template limitations.
- Expert listening and transcription remain necessary.

## Compatibility
- Retains the v0.5.0 maqam-profile endpoint and all previous APIs and modules.
- No database migration; no legacy schema changes.
- Version: 0.5.1.
