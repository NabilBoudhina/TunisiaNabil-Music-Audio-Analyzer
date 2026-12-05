# TNMAA V1.2.0 — YouTube Campaign & Advertising Research Lab

## Added
- Imports researcher-provided daily paid-campaign CSV exports with campaign ID/name, optional video ID, date, impressions, clicks, cost, currency, video views and conversions.
- Stores paid campaign data in a dedicated table, separate from YouTube Studio snapshots and audio analysis records.
- Adds campaign inventory and daily CSV export endpoints.
- Adds explicit pre/during/post date-window analysis for a selected campaign (optionally filtered to a video).
- Recomputes aggregate CTR from total clicks / total impressions, CPV from cost / video views, and CPC from cost / clicks.
- Reports absolute and percentage differences between the during-campaign phase and the pre/post comparison phases.
- Adds an Arabic frontend panel for CSV import, campaign selection, phase date windows and results.

## Methodological safeguards
- No YouTube API/OAuth connection is implemented; source data must be exported and supplied by the researcher.
- Paid campaign records are never merged with YouTube Studio snapshots. Ad views and Studio views can have different definitions and attribution windows.
- Cost requires an ISO 4217 currency code. No currency conversion is performed; cost-derived measures are suppressed for phases containing multiple currencies.
- Phase date windows must be explicit and non-overlapping. Missing dates are not interpreted as zero.
- Rates are recomputed from aggregate numerators and denominators rather than averaged from daily percentages.
- Pre/during/post differences are descriptive, not causal estimates. Campaign setup, targeting, audience, geography, budget, auction conditions, attribution and concurrent activity can confound comparisons.
- No synthetic or inferred campaign observations are created.

## Preserved
- All V1.1.0 YouTube Studio snapshot ingestion, YouTube × Audio descriptive association, and earlier TNMAA functions remain available.

## Validation
- Unit tests cover CSV parsing, currency requirements, CTR/CPV/CPC aggregation, multi-currency suppression, import, phase comparisons, non-overlap validation and daily export.
- API tests use synthetic fixtures only; they do not represent actual campaign performance.
