# Comparative Stem Analysis Protocol — TNMAA V0.9.6

## Purpose
Compare the same estimated stem category from two completed source-separation jobs using analyses already stored in TNMAA.

## Procedure
1. Create two source-separation jobs from recordings that may legitimately be analyzed.
2. Run stem analysis on each completed job.
3. Select both jobs and the same stem category in the Comparative Stem Dashboard.
4. Inspect the metric table and export the comparison CSV when needed.

## Reported values
The comparison includes available numeric fields from the core analysis: duration, sample/true peak estimates, RMS, crest factor, integrated LUFS, approximate LRA, spectral centroid/bandwidth/rolloff/flatness, tempo estimate and per-band relative energy percentages. Numeric stem-specific summaries such as vocal median F0 or drum onset count are included when present.

## Interpretation
`B − A` is a numerical difference only. It does not indicate improvement, quality, algorithmic preference or causality. Frequency-band energy percentages are descriptive distributions, not an EQ curve. LUFS and dynamics depend on arrangement and duration. Different models, model checkpoints, source material and separation artifacts limit direct comparability. Review source and stem audio by listening, retain provenance hashes, and document model/checkpoint details in thesis reporting.

## Data integrity
The API reads only stored analyses for the selected job IDs and matching stem name. It does not rerun analysis, create missing measurements, or interpolate absent values. A comparison requires a stored result for both jobs.
