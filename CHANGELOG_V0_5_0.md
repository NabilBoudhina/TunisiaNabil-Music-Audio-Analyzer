# TNMAA v0.5.0 — Advanced Musicology Foundations

## Added
- New `backend/musicology.py` module for exploratory 24-division (quarter-tone) pitch-class profiling.
- Harmonic/percussive separation followed by a 24-bins-per-octave CQT representation folded into 24 pitch-class energy bins.
- Transparent, hand-authored simplified scale templates for Rast, Bayati, Hijaz, Saba, Nahawand, Kurd, Ajam and Sikah.
- Ranked tonic/maqam template candidates with similarity scores, normalized pitch-class entropy, and explicit limitations.
- New API endpoint: `POST /api/musicology/maqam-profile`.
- Advanced `/api/analyze` results now optionally include a `musicology` object; a maqam-module failure is isolated and does not discard the core audio analysis.
- New trilingual results panel with candidate list and quarter-tone pitch-class profile visualization.
- Four focused musicology unit tests.

## Scientific safeguards
- Similarity values are template similarities, not probabilities or confidence percentages.
- The module does not claim definitive maqam recognition, melody transcription, jins segmentation, modulation tracking, or proof of musical influence.
- Simplified templates do not represent every regional, historical, performance, or intonation variant.
- The analysis should be reviewed against a vocal/instrumental stem, listening evidence, and expert transcription.

## Compatibility
- Existing v0.4.3 core analysis, statistical analysis, projects, sessions, benchmark data, PDF reports, and prior APIs are retained.
- No database schema migration is required. The additional musicology result is stored inside the existing analysis JSON payload.
- Version: 0.5.0.
