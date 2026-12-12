# TNMAA API Route Security and Release Inventory — V1.6.0

**Status:** Review findings; no authentication or authorization changes are implemented by this document.  
**Branch:** `fix/lra-ebu-tech3342`  
**Review scope:** Targeted inspection of `backend/main.py` route definitions and database initialization. Not a full penetration test.

## 1. Release-blocking baseline

The inspected FastAPI application configures CORS with wildcard origins and does not show a shared authentication dependency on the representative routes below. The database tables reviewed do not consistently carry an owner identity. Treat the current API as a single shared workspace, not a safe public multi-user service.

Do not enable public account access, OAuth owner analytics, or Production multi-user deployment until identity, ownership enforcement, storage durability, upload controls, and cross-account tests are implemented.

## 2. Route groups observed

| Route group | Examples observed | Required security treatment before multi-user release |
|---|---|---|
| Health and public YouTube resolver | `GET /api/health`, `POST /api/youtube/resolve` | Health should expose no secrets or private operational detail. Resolver needs request throttling, URL validation, outbound request timeouts, and abuse controls. |
| Audio analysis and jobs | `POST /api/analyze`, `POST /api/analyze/jobs`, `GET /api/analyze/jobs/{job_id}`, `POST /api/analyze-batch` | Authenticate; apply owner-scoped job/result access; enforce byte, duration, file-count, concurrency, and processing-time limits; clean up failed jobs and files. |
| Musicology/intelligence uploads | phrase-analysis, melodic-detail, compare-melodies, maqam-profile, rhythm-pattern, ornamentation, vocal-stem and related upload routes | Authenticate private uploads; use a shared bounded streaming upload utility; validate content, not only filename suffix; enforce quotas and concurrency. |
| Analysis library | `GET /api/analyses`, `GET /api/analyses/{analysis_id}`, annotations, compare | Require owner-scoped reads/writes; comparison must verify both records belong to the caller. |
| Projects and sessions | `/api/projects`, `/api/sessions` CRUD and link routes | Require owner-scoped parent and child checks. Verify every linked analysis belongs to the same owner before creating links. |
| Benchmark corpus and reports | `/api/benchmarks` and report/evolution/export routes | Classify public reference corpus separately from private analyses; never expose private linked analysis payloads through shared benchmark endpoints. |
| Dataset/annotation/review routes | Timbre, multi-instrument, external-test and metadata operations | Define dataset-level ownership, reviewer roles, rights-sensitive access, and audit logs. |
| YouTube Studio/Ads/traffic/retention imports | CSV imports, snapshots, campaign/traffic/retention and music-section routes | Private owner-scoped data; validate source provenance; separate public Data API metadata from OAuth owner reports. |
| Exports and downloads | PDF, CSV, workbook, stem and source download routes | Every generated artifact and download identifier must be bound to an authorized owner; avoid predictable public paths. |

## 3. Concrete issues from inspected code

1. CORS is configured with `allow_origins=['*']`, broad methods, and wildcard headers. Replace only after defining the actual frontend origin set and cookie/token strategy; a guessed allowlist can break the app and does not itself provide authentication.
2. The inspected route signatures for analyses, projects, sessions, benchmark records, uploads, and job polling do not show a consistent authenticated-user dependency or owner predicate.
3. `POST /api/analyze/jobs` streams request data in 1 MiB chunks but has no visible total-byte ceiling in the inspected handler. A chunked read is not a file-size limit.
4. Several synchronous upload handlers copy the full uploaded file into temporary storage without a shared visible byte ceiling.
5. `POST /api/analyze-batch` caps the number of files at 12, but the inspected handler does not show a shared aggregate byte limit or duration limit.
6. `GET /api/analyze/jobs/{job_id}` retrieves a job by ID without an owner predicate in the inspected SQL.
7. `GET /api/analyses` and detail/annotation/compare handlers access the shared analysis table by ID without an owner predicate in the inspected SQL.
8. Project/session handlers similarly query by IDs without a visible caller identity or ownership check; adding a user ID to only the parent table would not fix all linked-record paths.
9. Job workers, retry/recovery, checkpoint paths, source separation outputs, report exports, and download endpoints must be reviewed for ownership propagation and safe file path handling.
10. Benchmark endpoints can join benchmark tracks to analyses. Shared benchmark classification must not inadvertently expose private user uploads.

## 4. Upload protection design requirements

- Centralize uploads in one streaming helper that rejects requests exceeding a configured per-file byte limit before writing the excess bytes.
- Enforce aggregate batch limits, maximum file count, audio duration, decoded sample count, and allowed codec/container checks.
- Use generated storage names; never trust client filenames as filesystem paths.
- Store uploads outside publicly served directories and bind file metadata to owner and analysis/job IDs.
- Apply per-user quotas, global concurrency limits, queue backpressure, processing timeouts, and cleanup policies.
- Ensure error paths remove temporary files and partial job directories.
- Add tests for boundary size, oversized chunked body, invalid content with valid extension, duplicate names, traversal-like filenames, interrupted uploads, and simultaneous requests.
- Do not claim protection based solely on reverse-proxy settings unless the deployed proxy limit is confirmed and tested.

## 5. Two-user authorization test matrix

Use synthetic test identities and records only.

| Scenario | Expected result |
|---|---|
| Anonymous caller requests private analyses/projects/sessions | 401 or equivalent deny |
| User A reads User B analysis/project/session/job | 404 or 403; no record data leaked |
| User A updates/deletes User B record | denied; record unchanged |
| User A links User B analysis into A project/session | denied; no relationship created |
| User A compares A analysis with B analysis | denied |
| User A requests B report/export/stem/download | denied |
| User A submits oversized or over-quota upload | rejected before unbounded disk/CPU use |
| Public benchmark query includes a private linked analysis | private result omitted or request denied |
| Revoked/expired session is reused | denied |
| YouTube owner report requested for an unconnected channel | denied |

Each route must have positive owner access, cross-owner denial, anonymous denial, malformed-input, and error-path tests where applicable.

## 6. Ordered release gates

1. Complete route inventory and identity/session design.
2. Implement one authenticated principal dependency and consistent owner-scoped data access.
3. Implement parent-child ownership validation for all relationship tables and worker jobs.
4. Add bounded upload handling and rate/concurrency controls.
5. Replace wildcard CORS with deployment-configured explicit origins after frontend behavior is tested; add CSRF protection if cookie sessions are used.
6. Add versioned additive schema migrations, legacy data claim workflow, backup verification, and rollback.
7. Pass full CI, two-user authorization matrix, upload abuse tests, and migration tests.
8. Verify Preview deploy and runtime health, then conduct a controlled Production rollout with a rollback plan.

## 7. Current release decision

**BLOCKED for public multi-user and OAuth release.** The current single-workspace application may continue as a controlled prototype, but its shared endpoints must not be represented as account-isolated. This document does not implement any controls, change CORS, change schema, or authorize Production deployment.
