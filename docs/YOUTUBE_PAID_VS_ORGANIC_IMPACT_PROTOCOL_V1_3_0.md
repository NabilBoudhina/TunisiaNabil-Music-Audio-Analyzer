# YouTube Paid vs Organic Traffic Impact Protocol — TNMAA V1.3.0

## Purpose

This module compares researcher-supplied YouTube Studio traffic-source rows with researcher-supplied Google Ads campaign rows for the same video and date interval. It is descriptive research support, not an attribution model or causal-lift estimator.

## Inputs

### YouTube Studio traffic-source CSV

Required columns (aliases are accepted):

- `Video ID`
- `Date` (`YYYY-MM-DD` or recognized Studio date)
- `Traffic source`
- `Views`

Optional columns:

- `Watch time (hours)`
- `Average view duration (seconds)`; `MM:SS` and `HH:MM:SS` are accepted
- `Subscribers gained`
- `Impressions`
- `Impressions click-through rate (%)`

A sample file is available at `data/templates/youtube_traffic_source_template_v1_3_0.csv`, and through `/api/youtube-impact/traffic-template.csv`.

### Google Ads campaign CSV

Use the V1.2.0 import workflow. The campaign rows must include the same `Video ID` and `Date` interval for the impact report to find a matching campaign/video pair.

## Traffic-source classification

The application does not infer organic views from aggregate YouTube Studio video totals. It classifies each supplied `Traffic source` label as:

1. `paid_advertising`: a label explicitly containing an advertising/paid/promoted term.
2. `organic_youtube`: a conservative allowlist of recognized YouTube discovery/navigation sources (for example YouTube Search, Browse features, Suggested videos, Channel pages, Playlists, Shorts feed, Notifications and End screens).
3. `non_paid_other`: a named source not matched by the paid or recognized YouTube-organic allowlists (for example External).
4. `unknown`: blank or explicitly unknown labels.

Review the exact source labels in each imported report. YouTube Studio labels may vary by language, export format and report configuration. Unrecognized labels are not silently treated as organic.

## Aggregation

- Rows are grouped by video, date and traffic-source label; duplicate keys within one CSV are rejected.
- The report aggregates the selected inclusive date interval.
- Views, watch time, impressions and subscribers gained are summed only from non-missing values; a metric with no values remains `null`.
- Average view duration is weighted by views when both fields are present.
- Google Ads campaign totals are computed independently using the V1.2.0 aggregation and currency safeguards.
- Google Ads video views and YouTube Studio paid-source views are displayed side by side, never added or assumed equivalent.
- Missing dates are not treated as zero.

## API

- `POST /api/youtube-impact/import-traffic-csv`
- `GET /api/youtube-impact/traffic-template.csv`
- `GET /api/youtube-impact/videos`
- `POST /api/youtube-impact/report`
- `GET /api/youtube-impact/traffic.csv?video_id=...`

The report request body is JSON with `video_id`, `campaign_id`, `start_date`, and `end_date` (`YYYY-MM-DD`). Both traffic-source and campaign rows must exist for the same video and selected period.

## Interpretation limits

- `organic_youtube` is a source-label allowlist, not a guarantee that every view is free of all promotional influence. Verify the source taxonomy in the original Studio export.
- `non_paid_other` is not included in the `organic_youtube` subtotal.
- Google Ads and YouTube Studio may apply different view definitions, attribution rules, processing windows and reporting scopes. Their view totals are not expected to match exactly.
- A temporal increase in non-paid or organic-source views after a campaign does not prove that the campaign caused it. Seasonality, other promotions, content distribution, audience mix and platform changes may confound the comparison.
- No currency conversion is performed; campaign cost is shown only under the V1.2.0 currency consistency rules.
- The automated tests use synthetic fixtures and validate software behavior, not the accuracy of real campaign attribution.
