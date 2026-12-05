# TNMAA V1.0.0 — Research Readiness & Data Audit

## Added
- Transparent benchmark research-readiness endpoint: `/api/benchmarks/{set_id}/readiness`.
- CSV export of readiness checks, metric coverage, and summary counts.
- Dashboard panel for coverage, provenance metadata, rights documentation, and missing reference/experimental analyses.
- Separate reporting of recording metadata and rights documentation; the app does not infer a link between metadata records and benchmark tracks.
- Explicit limitations explaining that completeness checks do not certify scientific validity, representativeness, audio identity, or legal rights.

## Preserved
- All V0.9.9 analysis, benchmark, evolution, stem analysis, source separation, project, dataset, statistics, and report workflows.
- Existing database tables and records; no destructive migration.

## Validation
- Readiness tests cover empty benchmark and real linked analysis/metadata cases.
- Synthetic test fixtures validate software behavior only; they are not empirical findings about Tunisian recordings.
