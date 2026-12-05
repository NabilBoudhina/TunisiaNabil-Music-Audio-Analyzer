# Stem-Aware Audio Analysis Protocol — TNMAA V0.9.5

## Scope
This version measures each generated stem independently and attaches results to the corresponding source-separation job. It does not claim that a stem is a perfectly isolated source.

## Workflow
1. Complete an optional Demucs separation job.
2. Verify the stem download and recorded SHA-256.
3. Run `POST /api/source-separation/jobs/{job_id}/analyze`.
4. Review the per-stem measurements and specialist outputs.
5. Retrieve stored outputs from `GET /api/source-separation/jobs/{job_id}/analyses`.
6. Export all stored stem measurements with `GET /api/source-separation/stem-analyses.csv`.

## Measurements
- All stems: sample peak, true peak estimate, RMS, crest factor, integrated loudness when measurable, approximate LRA, frequency-band energy, spectral centroid, bandwidth, rolloff, flatness and tempo estimate.
- Vocals: pYIN F0 contour and note-event candidates, subject to monophony and signal-quality limits.
- Drums: onset and beat-grid/rhythm descriptors; these are exploratory and should be checked by listening.
- Bass, other, guitar and piano: timbre descriptors including MFCC, spectral contrast and harmonic/percussive energy ratios.

## Interpretation cautions
- A stem's label describes the Demucs output channel, not guaranteed source identity.
- `other` is a residual mixture and may contain multiple instruments.
- Vocals can include backing vocals, reverberation and instrumental leakage.
- Bass stems may contain kick or low-frequency leakage.
- Drum stems may include percussive attacks from other sources.
- Integrated LUFS and other measurements of isolated stems are descriptive and are not directly equivalent to full-mix mastering targets.
- pYIN may fail on short, noisy, polyphonic or heavily processed vocal stems.
- Rhythmic pattern estimates are not automatically equivalent to named Tunisian rhythmic cycles.

## Provenance
Each analysis stores the separation job ID, model name, stem name, stem SHA-256 and timestamp. The original training and external-test annotation tables remain unchanged.
