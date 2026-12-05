# TNMAA V1.4.0 — YouTube Audience Retention Protocol

## Purpose
This module stores and descriptively analyzes researcher-supplied audience-retention curve points. It complements (but does not merge with) YouTube Studio metric snapshots, traffic-source rows, and Google Ads campaign records.

## Input schema
Required CSV columns:
- `Video ID`
- `Video time seconds` (numeric seconds, `MM:SS`, or `HH:MM:SS`)
- `Audience retention (%)` (0–100)

Optional columns:
- `Relative retention (%)` (0–100; retain only when its definition is documented)
- `Segment label` (researcher-entered musical section such as intro, verse, chorus, bridge)
- `Sample type` (e.g. absolute/relative or a researcher-defined extraction variant; do not mix types)

A video/sample group needs at least two unique time points. Duplicate video/time/sample points are rejected. Re-importing the same key updates the stored point. CSV upload limit: 5 MB.

## Analysis
The report calculates start/end retention, net percentage-point change, unweighted mean and median, min/max, trapezoidal time-weighted mean, least-squares slope in percentage points per minute, and adjacent changes. A drop or rise of at least 5 percentage points between adjacent supplied points is flagged descriptively. The 5-point threshold is a TNMAA heuristic, not a YouTube-defined threshold.

Segment summaries group points by researcher-entered labels. Labels do not trigger automatic musical-form recognition.

## Interpretation limits
- The input is a sampled curve, not viewer-level event data.
- A local rise may be consistent with replay/rewatch interest, but does not prove replay behaviour or explain its cause.
- A drop does not establish why a viewer left.
- Compare only compatible videos and curve definitions: duration, content type, time range, retention metric, sampling method, and source context should be documented.
- YouTube Studio does not necessarily provide a direct downloadable CSV of curve points for every report/account/content type. Use only points from an authorized, documented source or researcher transcription; do not fabricate intermediate points.
- The module does not infer track structure from audio. Musical segment labels must be entered by the researcher and supported by the musicological analysis.

## API
- `POST /api/youtube-retention/import-csv`
- `GET /api/youtube-retention/template.csv`
- `GET /api/youtube-retention/videos`
- `GET /api/youtube-retention/report?video_id=...&sample_type=...`
- `GET /api/youtube-retention/points.csv?video_id=...&sample_type=...`

## Research provenance
The database retains source filename, video ID, sample type, time point, retention values and segment label. The current schema does not capture the screenshot/page URL, extraction operator, exact Studio report configuration, or a formal review signature; record these in the research log before thesis use.
