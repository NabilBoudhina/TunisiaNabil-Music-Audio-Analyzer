# Rhythmic Pattern Lab — Method Notes (V0.6.1)

## Inputs

- Audio file (minimum four seconds).
- Assumed beats per bar: 2–8.
- Subdivisions per beat: 2, 3, 4, 6 or 8.
- Optional user-annotated reference vector with one non-negative value per grid slot.

## Processing

1. Load mono audio and compute harmonic/percussive source separation.
2. Estimate onset strength and onset events on the percussive component.
3. Estimate a beat sequence using librosa beat tracking.
4. Assign each onset to the nearest subdivision in the interval between consecutive detected beats.
5. Aggregate counts modulo the assumed bar length and normalize the resulting grid profile.
6. Optionally compare the observed profile with the user-supplied reference vector using cosine similarity. Circular shifts are evaluated because the first detected beat is not guaranteed to be the musical downbeat.

## Reported descriptors

- Onset count and number assigned to the beat grid.
- Normalized onset count per grid slot.
- Offbeat-onset ratio (slots not aligned with the first subdivision of each beat).
- Coefficient of variation of detected beat intervals.
- Optional best circular shift and cosine similarity to the supplied reference vector.

## Interpretation and limits

The meter and subdivision are user assumptions, not automatic time-signature recognition. Beat trackers can select half-time, double-time or a competing pulse. Circular phase alignment cannot correct beat-tracking errors or establish the true downbeat. The reference vector is researcher-provided; the software does not ship with unverified named regional rhythm templates. Similarity is descriptive, not probabilistic, and cannot identify a Tunisian, Arabic or Maghrebi rhythmic cycle by itself. Expert listening, annotated percussion stems and score-based validation are recommended.
