# TNMAA V1.7 — Phased Ownership and Legacy Data Migration Plan

Date: 2026-12-12
Branch: fix/lra-ebu-tech3342
Status: Design and test plan only — no schema or runtime changes authorized by this document.

## 1. Purpose and release boundary

This plan defines a safe route from the current single-workspace SQLite prototype to account-isolated TNMAA use. It is intentionally additive and staged. It does not enable Google OAuth, set TNMAA_ENFORCE_AUTH, run migrations, alter Production, or claim that account isolation is implemented.

The current Preview branch remains a controlled prototype. Production remains untouched. The release verdict remains HOLD until the acceptance gates in §9 pass.

## 2. Current verified baseline

Static review of backend/main.py, backend/auth_routes.py, core/database.py and backend/migrations shows:

- Google OIDC routes exist, but sign-in depends on configured Google secrets and installed identity tables.
- The API authentication middleware is opt-in. The legacy _request_owner helper can return None and some handlers then use unscoped SQL.
- The analyses and analysis_jobs base tables are created without owner_user_id in init_db().
- Projects, sessions, benchmark data, annotation/dataset data and YouTube reporting tables are currently shared-schema resources without a complete owner/role model.
- Job polling and annotation update paths have no consistent caller-to-record ownership check.
- SQLite remains the current database adapter; this plan does not represent a PostgreSQL migration.
- Render Free filesystem durability and backup/restore have not been verified.
- Existing upload limits (20 MiB per audio file and 120 MiB aggregate for analyze-batch) do not establish request-ingress limits, decoded-duration limits, quotas, or concurrency controls.

## 3. Data classification before schema design

Every table and route must be classified before assigning ownership. Do not indiscriminately add owner_user_id to shared reference data.

| Data class | Examples | Intended access model |
|---|---|---|
| Private user content | analyses, jobs, projects, sessions, user uploads, exports | Owner-scoped |
| Private channel analytics | YouTube snapshots, ads, traffic, retention and music-section imports | Owner-scoped; channel connection/permission checks |
| Shared reference corpus | Published benchmark metadata and public reference tracks | Public/read-only or curator-managed |
| Research datasets | Timbre annotations, external-test annotations, reviews, model runs | Dataset owner + explicit researcher/reviewer roles |
| Identity/security | users, sessions, OIDC attempts, audit events | Identity subsystem; least privilege |
| Derived artifacts | PDFs, stems, checkpoints, temporary audio | Inherit ownership from source record and job |

A linked private analysis must never become public merely because it is attached to a shared benchmark record.

## 4. Legacy data preservation and claiming

Do not automatically assign all existing records to the first account that signs in.

Before migration:
1. Take a consistent SQLite backup and verify it can be restored into an isolated test database.
2. Inventory row counts, table schemas, foreign keys, indexes, file references and orphan records.
3. Generate a read-only legacy manifest containing table name, row count, min/max identifiers and a checksum; do not include audio contents or secrets.
4. Decide explicitly whether the existing single-workspace corpus belongs to one administrator/research workspace, remains shared reference data, or is split into individually claimed records.
5. Record that decision in a migration manifest with operator, timestamp, source database checksum and mapping rules.

Safe initial policy:
- Preserve existing analysis rows as legacy workspace records in a clearly designated workspace, not silently as a personal account's records.
- If a single administrator claim is chosen, require explicit owner confirmation and an auditable one-time claim operation.
- Keep benchmark metadata separate from private analysis payloads.
- Never delete or rewrite original analysis JSON during the ownership migration.
- Keep a reversible mapping from each legacy ID to its new workspace/owner classification.

## 5. Additive migration sequence

### Phase A — Identity foundation (existing V1.7.0/V1.7.1 groundwork)
- Verify users, sessions, audit events and OIDC attempt migrations on a disposable database.
- Verify migration idempotency, rollback/restore procedure and schema-version recording.
- Keep OAuth disabled until secrets, redirect URI, HTTPS, session-cookie behavior and storage prerequisites are verified.

### Phase B — Workspace and ownership primitives
- Introduce an explicit workspace/tenant entity and membership/role relation.
- Define roles such as owner, researcher, reviewer and read-only collaborator, with route-specific permissions.
- Add nullable migration columns or relationship tables first; do not enforce NOT NULL until legacy mapping is complete.
- Add indexes for owner/workspace-scoped access.
- Avoid using user email or display name as a stable foreign key; use immutable internal user IDs.

### Phase C — Private content ownership
- Add workspace/owner linkage to analyses, jobs, projects, sessions and private exports.
- Add explicit ownership for private YouTube reports/imports.
- Bind uploaded files, checkpoints, stems and generated reports to an owned parent record.
- Add composite relationship constraints or equivalent transactional checks for project-analysis and session-analysis links.
- Validate that every referenced child belongs to the same workspace as its parent before insert, update, comparison or export.

### Phase D — Worker and artifact propagation
- Persist owner/workspace identity at job creation.
- Carry the same identity through queue claim, retry, checkpoint, worker completion and resulting analysis creation.
- Scope polling, cancellation, retry and download by owner/workspace.
- Make artifact paths opaque and generated; never trust client filenames or job IDs as filesystem paths.
- Ensure cleanup and retention jobs preserve ownership boundaries.

### Phase E — Research corpus and reviewer permissions
- Separate shared benchmark metadata from private linked analysis records.
- Define dataset ownership and curator/reviewer permissions for timbre and external-test datasets.
- Derive reviewer identity from the authenticated principal and role, never from a submitted reviewer-name form field.
- Audit every accept/reject/review and model-evaluation action.

### Phase F — Enforcement
- Remove owner-is-None global fallbacks from private routes.
- Require a principal on every private route when multi-user mode is enabled.
- Use a centralized authorization/data-access layer, but retain explicit owner predicates at the SQL/query boundary.
- Default deny for missing identity, missing owner, mismatched parent/child, revoked session or unrecognized role.
- Configure explicit CORS origins and CSRF protections consistent with the selected session strategy.
- Only after tests pass, enable enforcement on Preview; never toggle Production as part of this work.

## 6. Required route-level test matrix

Use synthetic users A and B and synthetic records. Tests must run against a disposable migrated database.

| Test | Expected |
|---|---|
| Anonymous access to private list/detail | 401 |
| A reads A's analysis/project/session/job | Allowed |
| A reads B's analysis/project/session/job | 404 or 403; no data leak |
| A updates/deletes B's record | Denied; record unchanged |
| A compares A analysis with B analysis | Denied |
| A links B analysis to A project/session | Denied; no link inserted |
| A polls/cancels/retries B job | Denied |
| Worker completes A job | Result remains owned by A |
| A requests B PDF/stem/export/checkpoint | Denied |
| User with no reviewer role submits review | Denied |
| A reads B's private YouTube report | Denied |
| Public benchmark includes private analysis | Private payload excluded |
| Revoked/expired session | 401 |
| Legacy row without completed mapping | Not exposed to arbitrary account |

Every private route requires positive-owner, anonymous, cross-owner, malformed-input and error-path tests where applicable.

## 7. Operational and storage prerequisites

- Confirm persistent database and upload storage rather than assuming Render Free filesystem durability.
- Establish automated backups, retention, restore drills and a documented recovery point objective.
- Define maximum audio duration and decoded sample count, request-body ingress limits, aggregate limits for every multi-file route, per-user quotas, concurrency, queue backpressure and processing timeouts.
- Add file-content/container validation, not only filename-extension checks.
- Verify cleanup of partial uploads, abandoned jobs, checkpoints and expired artifacts.
- Verify observability without logging credentials, session tokens, private audio, or sensitive report contents.

## 8. Rollout and rollback

1. Create a disposable copy of the Preview database and test all migrations there.
2. Run migration and data-integrity tests; compare manifest counts/checksums before and after.
3. Deploy additive schema code to Preview only, with enforcement still disabled.
4. Run the two-user matrix and full existing regression suite.
5. Verify sign-in and sign-out only after identity configuration and schema are ready.
6. Enable enforcement on Preview only and repeat tests.
7. Perform backup/restore and real-audio workflow tests.
8. Prepare a written Production change plan, maintenance window and rollback procedure.
9. Production deployment requires a separate explicit approval; no Production changes are included here.

Rollback must restore the verified pre-migration backup or use a tested reverse migration. Do not rely on dropping columns or deleting records as rollback.

## 9. Acceptance gates — all required

- [ ] Legacy data manifest and verified restore completed.
- [ ] Data classification and legacy ownership decision approved.
- [ ] Versioned additive migrations tested on disposable copy.
- [ ] Every private route has explicit authenticated principal and owner-scoped query.
- [ ] Every parent-child link validates same-workspace ownership.
- [ ] Worker/job/artifact ownership is propagated and tested.
- [ ] Reviewer/admin permissions are enforced from authenticated roles.
- [ ] Two-user authorization matrix passes.
- [ ] Full CI and migration regression suite pass.
- [ ] Upload ingress, duration, decoded-size, quota and concurrency controls verified.
- [ ] Persistent storage and backup/restore verified.
- [ ] Preview sign-in, analysis, comparison, export and real-audio workflows pass.
- [ ] Separate Production approval and rollback plan obtained.

Until every applicable gate is evidenced, the public multi-user release decision remains **HOLD**.

## 10. Explicit non-actions in this plan

This document does not modify application code, database schema, environment variables, Google OAuth settings, Render plan, Production service, or existing user data. It is a design and test sequence to guide the next isolated implementation steps.


## 11. Review of the existing V1.7.0 identity migration (static inspection)

The current `backend/migrations/v1_7_0_google_identity.py` was inspected after this plan was drafted. It creates identity/session/audit tables and adds nullable `owner_user_id` columns to the tables listed in `OWNED_TABLES`. It intentionally leaves legacy ownership NULL and does not automatically claim old records.

This is a useful additive foundation, but **it is not yet a complete multi-user ownership migration**:

1. It does not create a workspace/tenant or membership/role model.
2. It adds nullable owner columns only; it does not backfill or classify legacy rows, and it does not make private records inaccessible when owner is NULL.
3. It does not create composite constraints proving that a child record and its parent share the same owner/workspace.
4. The migration includes shared/research tables such as benchmark and dataset tables in the same generic owner-column list, although their access model must first be decided. Adding an owner column alone does not establish the correct public/curator/reviewer policy.
5. It does not update route SQL, job workers, artifact paths, or export/download authorization.
6. It does not demonstrate backup/restore, migration rollback, two-user authorization tests, or persistent storage.

Accordingly, do not treat successful application of V1.7.0/V1.7.1 as enabling account isolation. The migration remains opt-in and must only be run against a verified backup after the table classification and legacy ownership policy are approved. Before any Preview rollout, add tests proving that an existing database with legacy rows can be migrated without modifying analysis JSON or row identifiers, that a second run is idempotent, and that failures roll back atomically.

## 12. Route and worker code inspection (development branch)

A static inspection of `backend/main.py` on the development branch confirms the following concrete gaps. These are code-path findings, not assumptions about the deployed runtime:

1. `_request_owner()` returns `None` when no authenticated user is attached to the request. Several private routes interpret that value as legacy single-workspace mode and execute unscoped SQL. This affects analysis listing/detail, pairwise and relative comparison, annotations, project/session operations and some export paths. Enabling middleware must be paired with removal of these fallbacks; middleware configuration alone is not a substitute for scoped queries.
2. The background job creation endpoint `POST /api/analyze/jobs` does not accept a `Request` or persist an owner on the `analysis_jobs` row. `GET /api/analyze/jobs/{job_id}` also has no principal and fetches a job by ID alone. The worker's result persistence path therefore cannot prove that the output belongs to the initiating account.
3. `PATCH /api/analyses/{analysis_id}/annotations` has no `Request` parameter and selects/updates the analysis by ID alone.
4. Project-analysis and session creation code validates child analysis ownership when an owner exists, but the legacy fallback branch remains unscoped. Multi-user rollout must make a missing principal fail closed and validate ownership in the same transaction as each link write.
5. The migration's nullable owner columns do not fix any of the above route behavior. Existing NULL-owner rows and newly created job rows must remain inaccessible to ordinary accounts until an explicit legacy-data policy and ownership assignment process is approved.

### Required implementation order before enabling multi-user mode

- Introduce a shared principal dependency that returns 401 when private routes have no authenticated principal in multi-user mode.
- Update every private handler to require that dependency; eliminate `if owner ... else unscoped SELECT/UPDATE/DELETE` branches for private resources.
- Add `owner_user_id` to job creation, job polling, retry/cancel operations, worker context and result insertion; authorize job access by both job ID and owner.
- Add request/principal checks and owner-scoped SQL to annotation read-modify-write, using a transaction to avoid time-of-check/time-of-use gaps.
- Add two-account tests for analyses, annotations, projects, sessions, jobs, comparisons and exports, including cross-owner IDs and NULL-owner legacy records.
- Keep shared benchmarks and research datasets on explicit public/curator/reviewer policies rather than treating every table as ordinary private user content.

No application code, database, environment variable, OAuth configuration, or Production service was changed as part of this inspection. These findings reinforce the current HOLD decision.
