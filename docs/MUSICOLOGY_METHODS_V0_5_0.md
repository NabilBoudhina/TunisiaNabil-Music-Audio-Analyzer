# TNMAA v0.5.0 — Exploratory maqam / modal profile method

## Purpose
This module provides an interpretable exploratory description of pitch-class energy in 24 equal divisions of the octave. It is intended as a research aid for inspecting quarter-tone-sensitive tonal distributions, not as a definitive maqam detector.

## Processing outline
1. Load audio as mono at 22,050 Hz.
2. Apply harmonic/percussive source separation and retain the harmonic component.
3. Compute a constant-Q transform with 24 bins per octave over seven octaves.
4. Fold CQT magnitudes into 24 quarter-tone pitch-class bins and average over time.
5. Normalize the 24-bin vector and calculate normalized Shannon entropy.
6. Compare the observed profile with circularly shifted, simplified scale-degree templates for Rast, Bayati, Hijaz, Saba, Nahawand, Kurd, Ajam and Sikah.
7. Rank candidates using cosine similarity.

## Interpretation
- A higher template similarity means that the global pitch-class energy distribution is more aligned with that simplified template under the stated calculation.
- The score is not a probability, calibrated confidence, or evidence that a composition belongs to a maqam.
- The tonic candidate is a pitch-class alignment hypothesis, not a verified tonic or finalis.
- Global pitch-class energy does not preserve melodic order. It cannot establish melodic contour, phrase grammar, jins succession, modulation, cadence, or quotation.

## Limitations and recommended research protocol
- Real maqam practice includes context-dependent intonation, non-equal-tempered intervals, ornamentation, jins combinations, modulation, and regional/performance variants.
- Polyphonic accompaniment and percussion can obscure melodic pitch content despite harmonic/percussive separation.
- CQT binning on an equal quarter-tone grid is a coarse approximation and does not measure expressive tuning deviations precisely.
- For a defensible case study, compare the full mix with isolated vocal/lead stems where available, manually annotate melodic phrases, document the tuning reference and recording conditions, and have a qualified musician validate candidate interpretations.
- Use more than one passage where possible; a single global profile may hide modulations and section-specific modal changes.

## API
`POST /api/musicology/maqam-profile` with multipart field `file` accepts MP3, WAV, FLAC, OGG or M4A. The regular `POST /api/analyze` response includes the `musicology` field when advanced analysis is enabled and the module succeeds.

## v0.5.1 phrase-level extension
The phrase-analysis endpoint reuses the pYIN contour extracted from an isolated lead stem. Overlapping windows (default 8 seconds, 4-second hop) are summarized as voiced-probability-weighted 24-bin pitch-class profiles. Each window is independently ranked against the same simplified templates. Changes in the top-ranked template across adjacent windows are reported as candidate profile shifts only. They must not be described as confirmed maqam modulation or jins transitions without expert score/transcription validation.
