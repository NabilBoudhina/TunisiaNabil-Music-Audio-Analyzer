# TNMAA V0.5.2 — Jins, Intervals & Melody Similarity

## Added
- pYIN-derived melodic interval analysis from isolated monophonic stems.
- Sliding four-note windows ranked against transparent, simplified jins-shape interval templates.
- Transposition-invariant interval-sequence comparison using dynamic time warping (DTW).
- API endpoints: `/api/musicology/melodic-detail` and `/api/musicology/compare-melodies`.
- Trilingual interface controls for interval/jins analysis and two-stem melody comparison.

## Methodological safeguards
- Jins outputs are candidate shape matches, not confirmed jins or maqam labels.
- The current pYIN note-event representation is integer-MIDI/semitone quantized; it cannot reliably resolve Arabic quarter-tone intonation.
- Melody similarity is an exploratory interval-shape metric. It does not establish borrowing, copying, plagiarism, authorship, or influence.
- Analysis expects isolated, predominantly monophonic vocal/lead-instrument stems and requires expert listening/transcription review.

## Compatibility
- Existing analysis, project, session, benchmark, statistics, report, maqam-profile, and modal-timeline modules retained.
- No database schema migration required.
