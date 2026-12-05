# YouTube Campaign & Advertising Research Protocol — V1.2.0

## Research question
Describe how a paid YouTube advertising campaign's reported delivery and cost metrics differ across researcher-defined pre-campaign, during-campaign and post-campaign windows.

## Source and unit of observation
The input is a daily campaign export supplied by the researcher, typically exported from Google Ads. The stored unit is one campaign × date × video ID row. Campaign ID is the stable campaign identifier. Video ID is optional and enables filtering when the export contains video-level rows.

## Accepted CSV fields
Required: `Campaign ID`, `Date` (YYYY-MM-DD), `Impressions`, `Clicks`.
Optional: `Campaign`, `Video ID`, `Cost`, `Currency` (ISO 4217 such as TND or USD), `Video views`, `Conversions`.
When Cost is supplied, Currency is required. Use one currency per campaign reporting period where cost comparisons are intended. Do not mix account currencies or converted and unconverted cost columns.

## Aggregation
For each date window:
- Impressions, clicks, video views, conversions and cost are summed from daily rows.
- CTR (%) = 100 × total clicks / total impressions.
- CPV = total cost / total video views.
- CPC = total cost / total clicks.
- A cost-derived metric is omitted if cost is absent or multiple currencies occur within that phase.
- Daily rates are not averaged; aggregate rates are recomputed from aggregate counts.

## Phase design
The researcher supplies explicit inclusive start/end dates for `during` and at least one of `pre` or `post`. Windows cannot overlap. The comparison is between the during phase and each available comparison phase. `days_with_data` counts distinct dates represented in the import, not calendar days in the window. Missing dates are not assumed to have zero activity.

## Separation from YouTube Studio
Google Ads campaign exports and YouTube Studio analytics are maintained as separate datasets. Their views, reporting windows, attribution and metric definitions may differ. Do not add them together or treat them as interchangeable. To study organic performance, use the separate Studio snapshot module and document the relevant reporting window and traffic source filters.

## Interpretation limits
The module produces descriptive differences only. It does not estimate causal lift or incrementality. Campaign timing may coincide with organic recommendations, releases, external promotion, audience changes, seasonal effects, geography changes or other interventions. A causal design would require a pre-specified counterfactual strategy, suitable controls or an experiment, consistent definitions and sufficiently granular data.

## Provenance
Retain the original export, export date, account/report timezone, campaign type, objective, bidding strategy, targeting, geography, budget, attribution settings and any reporting filters in the research archive. The application records the source filename and daily imported rows but cannot independently verify the platform export.
