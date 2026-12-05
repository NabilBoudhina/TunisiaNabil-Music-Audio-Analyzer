# TNMAA V1.3.0 — Paid vs Organic Traffic Impact Analysis

## Added
- YouTube Studio traffic-source CSV import with provenance filename and daily video/source storage.
- Conservative source classification into paid advertising, recognized YouTube organic discovery/navigation sources, other non-paid sources, and unknown labels.
- Paid-vs-organic-source report for the same video and date interval as an imported Google Ads campaign.
- Views, watch time, weighted average view duration, subscribers gained, and traffic-source coverage summaries.
- Google Ads campaign metrics are shown separately from YouTube Studio traffic-source metrics.
- CSV template, source-record export, API endpoints, frontend controls and methodological protocol.

## Methodological safeguards
- Aggregate video-level Studio snapshots are not re-labelled as organic views.
- Unknown and unrecognized source labels are not silently counted as organic.
- Google Ads and Studio views are not combined or assumed equivalent.
- Missing days are not zero-filled; no causal effect is claimed.
- The existing V1.2.0 paid-campaign data path remains separate and unchanged.

## Validation
- Python compilation and frontend JavaScript syntax checks.
- Unit and API tests use synthetic fixtures; they do not validate real-world YouTube attribution or campaign lift.
