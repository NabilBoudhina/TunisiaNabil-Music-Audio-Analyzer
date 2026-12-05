# TNMAA V1.1.0 — YouTube Analytics & Music Performance

## Added
- Stores YouTube Studio metrics as dated snapshots, separately from audio analysis records.
- Imports UTF-8 YouTube Studio CSV files (up to 5 MB) with video ID/URL, date, optional benchmark-track ID and recognized performance metrics.
- Supports manual JSON snapshot ingestion and listing of linked videos and snapshot coverage.
- Adds a YouTube × Audio report using the latest dated snapshot per linked video and only real linked audio analyses.
- Calculates exploratory Pearson associations for available audio descriptors against views, watch time, average view duration, average percentage viewed and impressions CTR when at least three paired tracks exist and both variables vary.
- Adds CSV export and an Arabic dashboard panel with track-ID mapping guide, import status, paired observations and method limitations.

## Methodological safeguards
- No missing values are imputed; cumulative snapshots are never summed.
- CTR and average percentage viewed are stored as percentage units.
- One video may be linked to one benchmark track, and one benchmark track to one video in this release.
- Correlation is explicitly descriptive and not causal. Reporting windows, video age, paid promotion, audience, geography and traffic source remain potential confounders.
- No YouTube account access, OAuth, or automatic data retrieval is implemented.

## Preserved
- All V1.0.0 and earlier analysis, benchmark, research-readiness, source-separation, stem, dataset, statistics and report workflows.

## Validation
- Tests cover normalization, percentage units, CSV parsing/import, snapshot replacement, report joins and descriptive correlation behavior.
- Synthetic test fixtures validate code paths only; they are not empirical YouTube or audio findings.
