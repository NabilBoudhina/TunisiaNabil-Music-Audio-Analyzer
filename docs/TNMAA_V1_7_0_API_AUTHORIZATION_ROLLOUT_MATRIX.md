# TNMAA v1.7.0 API Authentication and Ownership Rollout Matrix

Status: planning/audit artifact only. This document does not enable authentication, alter runtime behavior, or authorize a production migration.

## Non-negotiable deployment gates

1. Google OIDC login must validate signature, issuer, audience, expiry, nonce and state. YouTube Analytics OAuth scopes must remain a separate, explicit consent flow.
2. Every private API request must resolve an active user from a server-side session. Fail closed when session/configuration is missing.
3. Every read, update, delete, export, report, and background-job operation must be scoped to the authenticated owner. Never authorize by opaque/integer resource ID alone.
4. Legacy records with NULL owner_user_id must remain inaccessible to ordinary subscriber accounts. Claim legacy data only through a separately reviewed administrator process.
5. CORS must use explicit production and preview origins; credentialed requests must never use wildcard origins.
6. Database, uploaded audio, derived stems, job checkpoints, and session state need durable storage, backups, and a tested restore procedure before multi-user production.
7. Login and session cookies require HTTPS, HttpOnly, Secure, SameSite policy, CSRF protection for state-changing requests, token rotation, expiry and revocation.
8. Do not run the identity migration against production until a verified backup and restore drill has succeeded.

## API route inventory requiring an explicit access decision

All routes below are currently part of the application route inventory. This matrix intentionally treats data-bearing routes as private by default. A route may be made public only after a documented decision and tests.

| Route family | Endpoints | Required authorization |
|---|---|---|
| Health | GET /api/health | Public minimal health only; no secrets or data |
| YouTube resolution | POST /api/youtube/resolve | Authenticated; rate-limited |
| Audio analysis | POST /api/analyze/jobs; GET /api/analyze/jobs/{job_id}; POST /api/analyze; POST /api/analyze-batch | Owner-scoped jobs, uploads, results and artifacts |
| Musicology/intelligence | POST /api/musicology/phrase-analysis; /melodic-detail; /compare-melodies; /maqam-profile; POST /api/intelligence/analyze; /rhythm-pattern; /ornamentation | Authenticated; any persisted inputs/results owner-scoped |
| Analysis records | GET /api/analyses; GET /api/analyses/{analysis_id}; PATCH /api/analyses/{analysis_id}/annotations; POST /api/compare; POST /api/compare/relative | Owner-scoped analysis IDs and exports |
| Projects | GET/POST /api/projects; GET/PATCH/DELETE /api/projects/{project_id}; POST/DELETE /api/projects/{project_id}/analyses | Project owner; child analysis must have same owner |
| Research sessions | GET/POST /api/sessions; GET/PATCH /api/sessions/{session_id} | Owner-scoped project/session relationships; distinguish these research sessions from login sessions |
| Benchmarks | GET /api/benchmarks and /api/benchmarks/{set_id}/evolution, /evolution.csv, /readiness, /readiness.csv, /report, /report.csv, /report.pdf; POST /api/benchmark-tracks/{track_id}/link-analysis | Private researcher datasets by owner; no cross-account linking |
| YouTube analytics | POST /api/youtube/snapshots; /import-csv; GET /api/youtube/videos; GET /api/youtube/benchmarks/{set_id}/report and /report.csv | Owner-scoped video records, snapshots and reports |
| YouTube advertising | POST /api/youtube-ads/import-csv; GET /api/youtube-ads/campaigns; POST /api/youtube-ads/campaigns/{campaign_id}/phase-report; GET /daily.csv | Owner-scoped campaign data |
| YouTube impact/traffic | POST /api/youtube-impact/import-traffic-csv; GET /traffic-template.csv; /videos; POST /report; GET /traffic.csv | Owner-scoped source data and reports |
| Retention | POST /api/youtube-retention/import-csv; GET /template.csv; /videos; /report; /points.csv | Owner-scoped retention data |
| Structure retention | POST /api/youtube-structure-retention/import-csv; GET /template.csv; /report; /sections.csv | Owner-scoped section data |
| Statistics and exports | POST /api/statistics/analyze; GET /api/export.xlsx; /export.csv | Authenticated; exports contain only the owner's records |
| PDF reports | GET /api/reports/analysis/{analysis_id}.pdf; /api/reports/project/{project_id}.pdf | Verify owner before generating or returning files |
| Dataset taxonomy/metadata | GET /api/dataset/music-taxonomy; /recording-metadata; /recording-metadata.csv | Taxonomy may be public after review; private metadata must be owner-scoped |
| Timbre annotations | POST/GET /api/dataset/timbre-annotations; GET /annotation-quality; /annotator-agreement; PATCH /timbre-annotations/{annotation_id}/review | Owner-scoped; reviewer roles required for review actions |
| Multi-instrument labels | POST/GET /api/dataset/multi-instrument-labels; PATCH /{label_id}/review; GET /multi-instrument-readiness; POST /multi-instrument-baseline-evaluation | Owner-scoped; reviewer/evaluator roles and dataset boundaries |
| Instrument ML evaluation | GET /api/dataset/instrument-readiness; POST /instrument-baseline-evaluation; /instrument-model-comparison; /instrument-repeated-evaluation | Owner-scoped datasets and results |
| External test set | POST/GET /api/dataset/external-test-annotations; PATCH /{annotation_id}/review; GET /external-test-readiness; POST /external-test-evaluation; GET /external-test-runs | Strong owner and role checks; prevent training/test leakage |
| Timbre CSV | GET /api/dataset/timbre-annotations.csv | Owner-scoped export |
| Source separation | GET /api/source-separation/status; POST /jobs; GET /jobs; GET /jobs/{job_id}/stems/{stem_name}; POST /jobs/{job_id}/analyze; GET /jobs/{job_id}/analyses; GET /compare; /comparison.csv; /stem-analyses.csv | Owner-scoped jobs, stems, paths and derived analyses; never trust client-supplied filesystem paths |

## Data model and ownership rules

- Identity key: (OIDC issuer, Google subject). Email is profile data, not a stable primary identity.
- Session cookie: opaque, high-entropy token; only SHA-256 token digest stored in the database. Cookie is HttpOnly, Secure, SameSite=Lax, path=/, with bounded expiry.
- Every top-level private record must carry owner_user_id. Child rows inherit authorization through a verified parent relationship; reject mismatched parent/child owners.
- Background jobs must persist owner_user_id at enqueue time and re-check ownership on status, cancellation, artifact retrieval and result retrieval.
- Filesystem artifacts must be stored under server-generated per-owner/per-job identifiers; never build paths directly from user input.
- Audit security-sensitive actions without recording raw tokens, OAuth credentials, or sensitive audio contents.

## Rollout sequence

1. Select and provision durable database and object/file storage; document cost and backup/restore behavior.
2. Test SQLite-to-target-database migration strategy or retain SQLite only if a genuinely persistent, single-writer volume is selected and operationally supported.
3. Implement login start/callback/logout with state, nonce, PKCE where applicable, strict redirect URI allowlist, session rotation and CSRF defense.
4. Add a fail-closed current-user dependency and session revocation/expiry handling.
5. Apply ownership checks to route families incrementally, beginning with analyses, projects, sessions, exports and background jobs.
6. Add role checks for shared research datasets and review/evaluation actions.
7. Add cross-user negative tests for every route family and artifact type.
8. Run backup/restore, migration rollback, restart, concurrent-worker and storage-permission tests in preview.
9. Deploy preview, verify smoke tests and data retention; only then request explicit production deployment approval.

## Current implementation boundary

The identity migration is not wired into application startup. Google token verification and session-store helpers are framework-independent foundations. No login routes, request authentication dependency, route-level ownership enforcement, production database migration, or production deployment are performed by these modules yet.
