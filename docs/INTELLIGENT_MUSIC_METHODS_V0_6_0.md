# TNMAA v0.6.0 — Intelligent Music Analysis Methods

## Scope
This release adds transparent, exploratory descriptors. It does not claim complete transcription, definitive instrument recognition, or validated classification of Tunisian/Maghrebi rhythmic cycles.

## 1. Harmony candidate ranking

1. Load the audio as mono at 22,050 Hz.
2. Apply harmonic/percussive source separation (HPSS) and retain the harmonic estimate.
3. Compute 12-bin CQT chroma with a 512-sample hop.
4. Average chroma in fixed 2-second windows.
5. Compare each normalized window vector with 24 normalized triad templates (12 roots × major/minor) using cosine similarity.

For normalized chroma vector `x` and normalized template `t`, the reported score is `x · t`. It is a template similarity, not a probability. The templates omit inversions, sevenths/extensions, suspensions, modal/non-tertian harmony and quarter-tone content.

## 2. Rhythm descriptors

1. Retain the percussive HPSS component.
2. Compute spectral-flux onset strength and detect onset times.
3. Estimate beat times with librosa's dynamic-programming beat tracker.
4. Report onset density, median inter-onset interval, coefficient of variation, a 12-bin IOI histogram, and an 8-bin beat-phase histogram.

The features describe event timing. They do not determine meter, groove identity, or named Tunisian/Maghrebi rhythmic cycles. Half/double-time ambiguity remains possible.

## 3. Timbre descriptors

For consecutive 2-second windows, compute mean spectral centroid, 85% spectral rolloff, spectral flatness, zero-crossing rate and 13 MFCC means. These values describe the mixed signal's spectral texture. They do not identify instruments. Equalization, effects, arrangement, source overlap and mastering affect the measurements.

## 4. Ornamentation candidate screening

The API first estimates monophonic F0 and note events with the existing pYIN vocal-stem workflow. Rule-based screening then flags:
- very short note events relative to the median note duration as grace-note-like candidates;
- four-note rapid alternation patterns as trill-like candidates;
- rapid stepwise three-note runs as flourish/run candidates.

These rules are deliberately conservative labels. They cannot reliably distinguish named ornaments or regional performance practice. Errors in F0 tracking and event segmentation propagate into the candidate list.

## 5. Recommended validation protocol

- Use an isolated lead vocal or lead instrument for note-event and ornament analysis.
- Listen to each candidate and correct note boundaries manually where necessary.
- Compare multiple window sizes and source stems for sensitivity analysis.
- For instrument recognition or regional rhythm classification, assemble a rights-cleared, labeled corpus and evaluate with train/test separation by recording/session, class-wise precision/recall/F1, confusion matrices and external validation.
- Do not interpret a candidate similarity as probability, authorship, influence or proof of borrowing.
