# TNMAA Automated Public YouTube and Audio Analysis Policy

**Decision status:** Approved product direction for the next development phase  
**Target branch:** `fix/lra-ebu-tech3342`  
**Scope:** Replace researcher-entered YouTube Studio analytics as the default workflow with automated analysis based on researcher-supplied audio, public YouTube metadata, and the internal Benchmark corpus.

## 1. Product principle

TNMAA should follow a **Zero Manual Analytics Input** principle. The researcher supplies either:
- an audio file that they are authorized to analyze; or
- a public YouTube video URL for metadata identification, with an audio file supplied separately when acoustic analysis is required.

TNMAA performs metadata retrieval, audio feature extraction, benchmark matching, statistical comparison, and report generation automatically wherever the required data are available.

The researcher must not be asked to manually enter or upload private YouTube Studio analytics as a prerequisite for the standard workflow.

## 2. Data sources and boundaries

### A. Researcher-supplied audio
The uploaded MP3/WAV (and other supported formats) is the source for measured acoustic and music-analysis features, subject to file validation and rights/authorization checks. Preserve the native sample rate and original source file; do not claim an audio analysis from a URL alone.

### B. Public YouTube information
For a public video URL, TNMAA may retrieve public fields through supported YouTube interfaces/APIs, such as:
- video ID and canonical URL;
- public title and channel name;
- publication date and duration, when available;
- public view count and public like count, when exposed;
- public comments or comment counts only when the official interface/API makes them available;
- public thumbnail and other public metadata.

Each field must retain source, retrieval timestamp, and availability status. Public counters are time-sensitive snapshots, not lifetime performance explanations. If a field is hidden, disabled, unavailable, or inaccessible, store it as unavailable; do not infer or fabricate it.

### C. Private YouTube Studio information
The standard TNMAA workflow must not depend on private channel-owner analytics, including:
- impressions and impressions CTR;
- watch time and average view duration from Studio;
- audience-retention curves and viewer-level analytics;
- subscriber gains and private traffic-source breakdowns;
- private campaign or monetization reports.

These fields are not public data. TNMAA must not claim to retrieve them from a public URL or derive their actual values from public views, likes, comments, or audio features.

The existing CSV importers and historical data may be retained temporarily for backward compatibility and auditability, but they are out of the default user workflow and are not required for automated reports. Do not delete historical records or legacy endpoints as part of the first UI change.

## 3. Automatic Benchmark matching

- `benchmark_track_id` remains an internal database key; it is not a researcher-facing CSV column.
- TNMAA should attempt deterministic matching using the available video ID mapping and internal track metadata (title, artist/channel, year, and known aliases).
- An unambiguous match may be linked automatically and logged with its matching basis.
- Ambiguous or conflicting matches must be marked **unmatched / ambiguous**. Do not silently attach a video to the wrong song and do not require arbitrary manual metric entry.
- A later review action may allow the researcher to confirm identity when the algorithm cannot establish it safely. This is identity verification, not manual analytics entry.

## 4. Automated workflow

1. Researcher uploads an authorized audio file, pastes a public YouTube URL, or supplies both.
2. TNMAA validates the input and resolves public video metadata where possible.
3. Audio analysis extracts available loudness, dynamics, frequency, stereo, rhythm, melodic, harmonic, and structural descriptors using existing TNMAA modules.
4. Benchmark matching links the analysis and public video record when the match is unambiguous.
5. TNMAA computes benchmark deviations, similarities, descriptive statistics, and associations only for genuinely available paired observations.
6. TNMAA produces a report with provenance, retrieval/analysis timestamps, missing-data flags, sample sizes, and methodological limitations.

A YouTube URL alone is not authorization to download or extract its audio. TNMAA must not download YouTube audio through an unsupported or unauthorized mechanism. Acoustic analysis requires a researcher-supplied or otherwise lawfully accessible audio source.

## 5. Reporting and scientific safeguards

Every reported value must be labelled as one of:
- **Measured:** computed directly from the supplied audio.
- **Retrieved public:** retrieved from a public YouTube source.
- **Calculated:** derived by a documented TNMAA formula from available inputs.
- **Statistical association:** computed from matched observations with sample size and method stated.
- **Unavailable:** not publicly exposed or not supplied.

Do not display private Studio metrics as if measured. Do not estimate CTR, watch time, or retention from views, likes, comments, channel size, or audio features. Do not interpret correlation as causation. Public view/like/comment counts must be timestamped and should not be compared as if they shared the same exposure period unless the study design accounts for video age and observation windows.

## 6. UI direction

The YouTube Analytics panel should be redesigned around:
- **Analyze audio** (file upload);
- **Resolve public YouTube video** (URL);
- **Automatic Benchmark match** (system-managed);
- **YouTube public metrics × Audio report** (automatically generated);
- **Export report** (optional CSV).

Remove the Studio CSV upload, manual CTR/Watch Time/Retention entry, and any wording that implies access to private Studio data from the standard interface. Keep optional export of readiness/report data where useful. Existing Studio CSV ingestion remains a legacy/advanced research path during migration, hidden from the default workflow and clearly marked as researcher-provided legacy data if retained.

## 7. Non-goals and release gates

This decision does not itself implement OAuth, private channel access, YouTube audio downloading, automated collection of historical view-count series, or new paid infrastructure.

Before release:
- add tests for public metadata field availability and source provenance;
- add tests for ambiguous/no-match Benchmark cases;
- verify private Studio fields are never populated from public data;
- verify reports distinguish retrieved, measured, calculated, unavailable, and statistical values;
- verify existing legacy records remain readable;
- test the complete upload/URL workflow and memory use on Render Preview.

Production deployment remains separate and requires successful validation. No paid Render resources or persistent storage are authorized by this decision.
