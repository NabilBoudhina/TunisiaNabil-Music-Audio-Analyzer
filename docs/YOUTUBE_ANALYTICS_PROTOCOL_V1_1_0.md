# YouTube Analytics & Music Performance Protocol — TNMAA V1.1.0

## Purpose
This module joins researcher-supplied YouTube Studio metric snapshots to the existing benchmark tracks, then displays descriptive paired observations alongside linked audio-analysis measurements. It is not a YouTube API client and does not retrieve private channel data.

## Workflow
1. In YouTube Studio, export an analytics CSV for the intended video(s) and a clearly documented reporting window.
2. Add a `benchmark_track_id` column to map each video to the corresponding TNMAA benchmark-track ID. The workspace lists the six track IDs. Each benchmark track can be linked to one video in this release.
3. Ensure the CSV contains a `Video ID` (or supported video URL) and a `Date` / `Snapshot Date` column. Supported metrics include Views, Impressions, Impressions click-through rate (%), Watch time (hours), Average view duration, Average percentage viewed, Likes, Comments, Shares and Subscribers gained.
4. Import the CSV from the YouTube Analytics panel. UTF-8 CSV files up to 5 MB are accepted. ISO dates and common English month-name dates are recognized; average view duration accepts seconds or `MM:SS` / `HH:MM:SS`. Re-importing the same video/date replaces that dated snapshot.
5. Generate the YouTube × Audio report. The report uses the latest dated snapshot for each linked video and includes audio measurements only when a real analysis is linked to that benchmark track.
6. Export the long-format track/snapshot table as CSV for further statistical work.

## Data model
- `youtube_videos`: one YouTube video ID, optional benchmark-track link and title.
- `youtube_metric_snapshots`: one row per video and snapshot date, with source type, original CSV filename and notes.
- Snapshot dates are not assumed to be equivalent reporting windows across videos. The researcher must record the YouTube Studio date range, filters, geography, traffic source and promotion context in research notes or an accompanying study log.

## Metric handling
- CTR and Average percentage viewed are stored as percentages (0–100). Values supplied as fractions from 0 to 1 are converted to percentage units; values with a `%` suffix are retained as percentage values.
- Views, impressions, watch time, average view duration, likes, comments, shares and subscribers gained are stored as non-negative numeric values.
- Missing values remain null. No imputation or normalization is performed.
- Cumulative snapshots are not summed. Only the latest snapshot date per video is selected for the benchmark report.

## Association analysis
The report calculates Pearson r between selected available audio descriptors (integrated LUFS, RMS, crest factor, spectral centroid and estimated tempo) and selected YouTube metrics (views, watch time, average view duration, average percentage viewed and impressions CTR). A coefficient is emitted only when at least three paired observations exist and neither variable is constant. The pairs and sample size are returned alongside the coefficient.

These are exploratory, descriptive associations only. They do not establish that an audio property caused views, retention, CTR or engagement. Views are not normalized for video age, paid promotion, audience size, release strategy, geography, traffic source or reporting-window length. For a defensible thesis analysis, harmonize reporting windows and compare like-for-like content, document advertising spend and campaign dates, consider rates normalized by impressions or exposure, and use a larger sample before inferential modelling.

## API
- `POST /api/youtube/snapshots` — create or replace a manual snapshot for a video/date.
- `POST /api/youtube/import-csv` — import a YouTube Studio CSV upload.
- `GET /api/youtube/videos` — list video mappings and snapshot coverage.
- `GET /api/youtube/benchmarks/{set_id}/report` — paired audio/YouTube report and descriptive associations.
- `GET /api/youtube/benchmarks/{set_id}/report.csv` — CSV export.

## Limitations
- No OAuth, YouTube Data API, or automatic account connection is included.
- YouTube Studio export schemas vary; this importer requires a video ID/URL and date field plus recognized metric headings.
- One video per benchmark track is supported to avoid ambiguous joins in this version.
- YouTube reporting definitions and data availability can vary by format, date range, privacy threshold and Studio report.
- The report is a data-joining and exploratory description tool, not causal inference or a substitute for a pre-registered statistical design.
