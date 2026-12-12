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


---

## 8. Follow-up route audit — 2026-12-12 (V1.6.1 Preview branch)

**Scope and method:** Re-read the current `backend/main.py`, `backend/auth_routes.py`, and `core/database.py` on `fix/lra-ebu-tech3342` after commit `76ec0daa412d1c16b7abe0dbb6ee66edaf492171`. The current FastAPI module contains 102 decorated application entries, including middleware/startup hooks; this is a static route review, not a penetration test.

### 8.1 Positive changes verified

- Audio uploads routed through `_write_upload_limited` are streamed in 1 MiB chunks and capped at 20 MiB per file; the helper removes partial files on errors and rejects empty files.
- CSV imports inspected in the five YouTube import handlers read at most 5 MiB + 1 byte before parsing.
- `POST /api/analyze-batch` now forwards the same `Request` to each call of `analyze(...)`, preserving the authenticated principal for result ownership when middleware is enabled.
- The source separation upload uses the shared 20 MiB audio upload helper.
- CI tests and source-package workflow for commit `76ec0da` completed successfully; Render Preview deployment for that commit reached `live`.

### 8.2 Remaining authorization blockers observed in current code

The global authentication middleware is opt-in. When disabled, `_request_owner` returns `None` for requests without a populated `request.state.user`; several handlers then execute unscoped SQL. When enabled, the middleware authenticates API requests, but authentication alone does not add owner predicates to handlers that do not scope their queries. Therefore enabling the middleware is not, by itself, an account-isolation fix.

Concrete examples observed in the current route definitions:

- `GET /api/analyze/jobs/{job_id}` selects a job by `id` only and has no `Request` parameter or owner predicate.
- `PATCH /api/analyses/{analysis_id}/annotations` has no request principal and updates by analysis ID.
- `GET /api/dataset/external-test-annotations`, review, readiness, evaluation, run-list, and CSV export routes include global dataset operations without caller ownership or role checks.
- Timbre review and multi-instrument review handlers accept reviewer identity as form data; a submitted reviewer name is not an authenticated reviewer role.
- Dataset readiness/model-evaluation endpoints query shared annotation tables globally.
- YouTube Studio, Ads, traffic-source, retention, and music-section import/list/report/export routes shown in the current route inventory do not consistently accept a request principal or apply owner predicates.
- Benchmark linking and shared benchmark reports require explicit classification and checks so private user analyses cannot be attached to or surfaced through shared reference endpoints.
- Project/session parent-child links and analysis comparisons still require cross-owner validation for every linked record; a principal on the request does not establish that linked IDs belong to the same owner.

### 8.3 Upload aggregate and resource-control gap

The 20 MiB limit is per file. `POST /api/analyze-batch` accepts up to 12 files, and `POST /api/musicology/compare-melodies` accepts two separately bounded files. The current code does not demonstrate an aggregate request-byte ceiling, decoded-duration/sample ceiling, per-user quota, or global concurrency limit for these operations. Do not describe these controls as implemented until they are added and tested.

### 8.4 Identity and storage boundary

- Google OIDC routes are present but return service-unavailable until all required Google settings and identity tables are configured.
- `core/database.py` remains a SQLite adapter and explicitly is not a PostgreSQL migration.
- No evidence in this review establishes durable storage for uploaded audio or SQLite data on the current Render Free service.

### 8.5 Release decision

**HOLD remains in force.** Do not enable `TNMAA_ENFORCE_AUTH`, configure public Google sign-in, merge to `main`, or deploy Production based only on the successful Preview deployment and CI. Required next work is a route-by-route owner authorization layer, parent-child ownership tests with two synthetic users, reviewer/admin role enforcement, aggregate upload and resource limits, and verified persistent storage with backup/restore testing.


---

## 9. Upload-limit verification update — 2026-12-12 (V1.6.1 Preview)

This section supersedes the aggregate-upload gap statement in §8.3 only for `POST /api/analyze-batch`; it does not close the broader resource-control gate.

### 9.1 Verified implementation on commit `4b91abcdc508b9d6ab056f4507bd9a4ae336fed6`

- Per-file audio streaming remains capped at 20 MiB by `_write_upload_limited`.
- `MAX_AUDIO_BATCH_UPLOAD_BYTES` is set to 120 MiB. The `/api/analyze-batch` handler measures buffered upload sizes and rejects an aggregate exceeding that ceiling before invoking individual audio analysis.
- The batch upload size helper preserves the file stream's current read position.
- Regression tests cover stream-position preservation and rejection of an over-limit batch before analysis.
- The complete Pytest workflow and V1.6.1 source-package workflow both completed successfully for this commit.
- Render Preview deployment `dep-dcembn9qm0vc73bec16g` reached `live`; application startup completed and the root endpoint returned HTTP 200.

### 9.2 Important boundary and remaining gaps

- The 120 MiB aggregate check occurs after the multipart request has been parsed and file data buffered by the framework. It limits downstream processing, but is **not** a server-ingress/body-buffering limit. A tested request-body limit at the proxy/server boundary is still required.
- `/api/musicology/compare-melodies` still needs a combined request-byte ceiling across its two files, in addition to per-file limits.
- Audio duration, decoded sample count, codec/content validation, per-owner quota, global concurrency, queue backpressure, and processing timeouts remain unverified or incomplete.
- No account-isolation or ownership control is added by this upload change.

### 9.3 Release decision

**HOLD remains in force.** The Preview deployment validates startup, not full real-audio workflow behavior, multi-user isolation, or Production readiness. Do not enable public multi-user access, live Google OAuth, or Production deployment based on this change.


---

## 10. Focused ownership trace — 2026-12-12 (V1.6.1 Preview branch)

**Scope:** Direct inspection of the current `backend/main.py` and `backend/auth_routes.py` after the upload-limit update. This is static code inspection, not a penetration test.

### 10.1 Confirmed fail-open legacy behavior

- `_request_owner(request)` returns `None` when the request is absent or `request.state.user` is not a dictionary with a non-empty string `user_id`.
- `GET /api/analyses` uses an owner predicate when an owner exists, but selects all rows from `analyses` when owner is `None`.
- `GET /api/analyses/{analysis_id}`, `POST /api/compare`, and `POST /api/compare/relative` similarly fall back to ID-only or unscoped analysis queries when owner is `None`.
- `GET /api/analyze/jobs/{job_id}` accepts no Request/principal and selects a job by job ID alone.
- `PATCH /api/analyses/{analysis_id}/annotations` accepts no Request/principal and selects/updates analysis content by analysis ID alone.
- `POST /api/analyze/jobs` creates a job row without an owner identity in the inspected INSERT statement. Its background worker updates jobs by job ID and worker lease identity; the public polling route currently does not bind the job to a caller.

### 10.2 Security consequence

A valid login session elsewhere in the application does not establish record ownership for these handlers. The owner-aware branches do not protect requests that reach the `owner is None` fallback, and ID-only job/annotation handlers have no caller-to-record check. Predictable or discovered record IDs can therefore cross the intended account boundary if these routes are exposed as a multi-user service.

### 10.3 Required remediation before public multi-user use

1. Make authenticated principal resolution mandatory on every private analysis/job route when multi-user mode is active; fail closed with 401 when absent rather than falling back to global reads.
2. Add an owner identity to analysis-job creation and persisted job rows; propagate it through worker completion to the resulting analysis.
3. Scope job polling, annotations, analysis detail, listing, and all comparison queries by the authenticated owner.
4. Validate ownership for every parent/child relationship and every referenced ID; deny mixed-owner comparisons and links.
5. Preserve any intentional single-workspace prototype behavior only behind an explicit non-public deployment mode, not as a fallback in a public multi-user configuration.
6. Add tests for anonymous denial, owner-positive access, cross-owner 404/403, cross-owner compare denial, job polling denial, annotation update denial, and worker result ownership propagation.

### 10.4 Release decision

**HOLD remains in force.** No authorization code was changed in this audit update. Do not enable public multi-user mode, live OAuth, merge to `main`, or deploy Production until the remediation and two-user regression suite pass.
