# TNMAA V0.9.5 — Stem-Aware Audio Analysis

## Added
- Analyze all available WAV stems from a completed source-separation job.
- Store per-stem analysis results with source job, model name, stem SHA-256 and timestamp.
- General audio measurements for each stem: loudness, peak, RMS, crest factor, frequency-band energy, spectral descriptors and tempo estimate.
- Vocal stem: optional pYIN-based melody/pitch contour analysis.
- Drum stem: optional onset-grid and rhythmic-pattern analysis.
- Bass, other, guitar and piano stems: timbre feature descriptors.
- Retrieve analysis history by separation job.
- Export stem analyses as long-format CSV.
- Frontend action to analyze stems and display per-stem metrics.

## Methodological limits
- All measurements are made on Demucs-generated estimated stems.
- Separation bleed and artifacts can bias measurements.
- pYIN is intended for predominantly monophonic vocal lines; polyphonic or backing-vocal material may produce unreliable contours.
- Drum onset-grid output is an exploratory rhythmic description, not an automatically validated Tunisian iqa classification.
- No instrument identity is inferred from the stem name. For example, `other` may contain multiple sources.
- No new accuracy claims or fabricated musical recordings are introduced.
