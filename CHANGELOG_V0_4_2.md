# TNMAA v0.4.2 — Academic Reports & Research Data

## Added
- Academic PDF report for a stored audio analysis.
- Project-level academic PDF report with project description, linked analyses, selected metrics, saved sessions, and linked benchmark records.
- Long-format CSV export for all analyses or a selected project.
- Expanded Excel workbook with research project, session, and benchmark metadata sheets while retaining the previous analysis sheets.
- Report download links in the web interface for projects and individual analysis results.
- English, French and Arabic report labels; bundled Noto fonts and Arabic shaping support for consistent PDF rendering across operating systems.

## Preserved
- Existing v0.4.1 SQLite schema and records.
- Existing analysis engines, project management, analysis sessions and benchmark manager.
- Original Excel analysis sheets and API routes.

## Scientific safeguards
- No missing values are fabricated or imputed.
- Reported indicators remain descriptive; estimates and known limitations are identified.
- Reports do not claim artistic quality, causal influence, or perceptual validity.

## Validation
- Python compile checks passed.
- Frontend JavaScript syntax check passed.
- API smoke tests passed for analysis PDF, project PDF, project CSV and expanded XLSX export.
