# TNMAA v1.7.0 — SQLite Ownership Migration and Implementation Plan

**Status:** Implementation plan only; no schema or runtime behavior changed by this document.
**Identity decision:** Google OpenID Connect.
**Target branch:** `feature/ebu-relative-musical-comparison`

## 1. Verified current SQLite baseline

The current `init_db()` in `backend/main.py` creates the following core tables without account ownership columns:

- `analyses`
- `analysis_jobs`
- `source_separation_jobs`
- `source_stem_analyses`
- `projects`
- `project_analyses`
- `analysis_sessions`
- `benchmark_sets`, `benchmark_tracks`
- `youtube_videos`, `youtube_metric_snapshots`
- `youtube_ad_campaign_daily`
- `youtube_traffic_source_daily`
- `youtube_retention_points`
- `youtube_music_sections`
- annotation, review, dataset metadata, and external-test tables.

The current database is a shared single-workspace store. Existing records must be treated as legacy-unassigned. Do not infer ownership from a filename, channel name, account email, or the fact that only one researcher currently uses the service.

## 2. Migration design

Use an explicit, versioned migration runner rather than adding ad-hoc `ALTER TABLE` statements to the ordinary application startup path.

### Migration metadata
Create a `schema_migrations` table with:
- `version` (unique integer or stable identifier);
- `applied_at` (UTC timestamp);
- `description`;
- `checksum` (migration content hash).

A migration must be transactional where SQLite supports it. It must stop on checksum mismatch or an unexpected schema state. Never silently mark a partially applied migration as successful.

### First additive migration — identity foundation
Create:
- `users`: internal UUID primary key; OIDC issuer; Google `sub`; email; email verification flag; display name; status; created/updated timestamps.
- Unique constraint on (`oidc_issuer`, `google_sub`).
- `user_sessions`: hashed opaque session ID, user ID, created/expiry/revoked timestamps, limited client metadata.
- Indexes for session hash, user ID, expiry, and revoked status.
- `audit_events`: actor user ID (nullable for system events), action, resource type/ID, timestamp, and minimal non-secret metadata.

Do not use email as the unique identity key. Do not store raw session identifiers.

### Second additive migration — ownership columns
Add nullable `owner_user_id` to private-resource roots and operational records, with indexes:
- `analyses`
- `analysis_jobs`
- `source_separation_jobs`
- `projects`
- `timbre_dataset_annotations` and corresponding reviewer/label ownership policy
- `external_test_annotations`, `external_test_runs` where appropriate
- private YouTube data roots and imports.

For child tables, ownership must be inherited and verified through the parent, or denormalized with a documented consistency constraint and tests:
- `project_analyses` → both project and analysis must have the same owner;
- `analysis_sessions` → owner must match project;
- `source_stem_analyses` → owner must match source-separation job;
- `youtube_metric_snapshots`, traffic, retention, music sections, and campaign rows → ownership must be validated through the associated video/account relation, not inferred from a public video ID alone.

Add a classification field to benchmark sets/tracks such as `public_reference`, `private`, or `legacy_unassigned`. Seeded public benchmark labels may be classified as public reference only after explicit review. A linked analysis remains private unless its owner explicitly publishes/shares it.

### Legacy records
All pre-existing private rows remain `owner_user_id IS NULL` / `legacy_unassigned` after migration. No first-login auto-claim. An administrator-only claim command must:
1. require an authenticated Google subject already mapped to a TNMAA user;
2. accept explicit record IDs or a reviewed whole-corpus manifest;
3. verify no record is already assigned to another user;
4. log the actor, timestamp, selected IDs/count, and migration manifest hash;
5. preserve original result JSON, file hashes, timestamps, and relationships;
6. run in a database backup copy first and support dry-run output.

## 3. Route authorization implementation order

Implement a single `get_current_user` dependency and a small set of repository/query helpers that require `owner_user_id`. Do not add scattered ad-hoc checks route by route without a common testable policy.

Suggested order:
1. Authentication and session lifecycle endpoints.
2. Analysis create/list/detail/delete and job polling/results.
3. Projects, project-analysis links, and sessions.
4. Source-separation jobs, stems, analysis, and downloads.
5. Private YouTube imports, snapshots, campaign/traffic/retention reports.
6. Exports (CSV/PDF/XLSX), comparison, and all report/download routes.
7. Annotation, review, dataset, and benchmark-management routes.

For every route, tests must cover anonymous denial, owner success, cross-owner denial, malformed IDs, and linked-resource mismatch. Background workers must carry the initiating owner ID and re-check it before publishing results or artifacts.

## 4. Google sign-in implementation boundary

Google OIDC login and YouTube Analytics authorization are separate features.

Initial login:
- Authorization Code flow with PKCE where supported by the chosen server/client arrangement.
- Validate state, nonce, issuer, audience, signature, expiry, and verified email.
- Use `(issuer, sub)` as external identity.
- Create an opaque server-side session and secure cookie.
- Do not request YouTube Analytics scopes during sign-in.

Later channel connection:
- separate consent and callback;
- minimal read-only Analytics scopes;
- explicit channel verification and account binding;
- encrypted refresh token storage;
- disconnect/revocation and audit events.

No live provider credentials are required for the mocked tests.

## 5. Storage and release constraint

Render Free local filesystem and SQLite are not a durable multi-user database or credential vault. Before public multi-user launch, select durable persistence, backup, restore, and encryption-key management. This plan does not authorize a paid database, persistent disk, or paid provider.

Until that decision and implementation are approved, authentication and YouTube OAuth must remain disabled in deployed environments. Production remains unchanged.

## 6. Acceptance gates

- Migration dry-run against a copy of the current database.
- Before/after row counts, foreign-key checks, file existence checks, and SHA-256 manifests.
- Backup restore demonstrated before ownership assignment.
- Google OIDC mocked tests pass, including replay, wrong issuer/audience, expiry, and nonce failures.
- Two-user isolation matrix passes for every private route and background artifact.
- Anonymous private-resource access is denied.
- Existing six-track research corpus and its analysis results remain unchanged.
- Full CI passes; Preview smoke test passes; security review approves before any Production rollout.

## 7. Explicit non-actions

This plan does not modify the live database, add ownership columns, create user accounts, configure Google credentials, enable OAuth, change Render services, or deploy Production.
