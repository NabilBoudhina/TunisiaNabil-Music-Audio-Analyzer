# V1.4.0 — YouTube Audience Retention & Viewer Behavior Lab

- Added researcher-supplied retention-curve CSV ingestion and persistent point storage.
- Added curve summaries: start/end, net change, mean/median, min/max, trapezoidal time-weighted mean, slope, and adjacent large-drop/rise flags.
- Added optional researcher-entered musical segment labels and per-label summaries.
- Added API listing, report, blank CSV template, and point export endpoints.
- Added an Arabic-first frontend panel with an SVG retention curve and descriptive event summaries.
- Kept YouTube Studio snapshots, traffic-source rows, Google Ads campaign data, and retention points in separate tables.
- No actual audience-retention values are supplied or fabricated; import requires user-provided curve points.
