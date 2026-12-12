# TNMAA — Account Isolation and Data Ownership Architecture (Design Draft)

**Status:** Design only; not implemented.  
**Branch:** `fix/lra-ebu-tech3342`  
**Purpose:** Define a safe sequence for evolving the current single-workspace research application toward authenticated multi-user operation without exposing existing research data.

## 1. Current baseline observed

The current backend initializes a shared SQLite database and exposes routes for analyses, projects, sessions, benchmark records, YouTube metric snapshots, and audio-analysis operations. The inspected route signatures do not show a consistent authenticated-user dependency or owner predicate. Existing records therefore must be treated as legacy/unowned until a verified ownership policy is implemented.

This design is based on the inspected application setup and representative routes. It is not a complete security audit.

## 2. Non-negotiable principles

1. **Deny by default:** No private record is readable or mutable without a verified authenticated identity and an ownership check.
2. **No implicit owner assignment:** Do not assign all existing records to the first account that signs in.
3. **Research integrity:** Preserve original analysis payloads, timestamps, file hashes, benchmark labels, and provenance during migration.
4. **Explicit sharing:** Public benchmark/reference data must be explicitly classified as public/shared; private projects and analyses remain private.
5. **OAuth follows identity:** YouTube channel connections cannot be implemented safely before TNMAA account identity and ownership are reliable.
6. **No paid resources without approval:** Architecture must remain deployable in the current environment until the owner explicitly approves a paid persistence option.

## 3. Proposed logical model

- `users`: stable internal user ID, normalized unique email or external identity subject, status, created/updated timestamps.
- `user_sessions`: hashed session identifier, user ID, expiry, revocation timestamp, creation metadata.
- `analyses.owner_user_id`: nullable only during controlled legacy transition; non-null for newly created private analyses.
- `projects.owner_user_id`: required for private projects.
- `analysis_sessions.owner_user_id`: derived/validated against project owner; an explicit owner column may be retained for efficient enforcement.
- `youtube_connections.owner_user_id`: required; one account may connect one or more channels under a documented uniqueness policy.
- `youtube_metric_snapshots.owner_user_id`: required for private owner analytics; public metrics must be separately identified and must not be confused with owner-authorized reports.
- Benchmark corpus records: classify each set/track as `public_reference`, `private`, or `unassigned_legacy`. Do not make legacy data public merely because it is in the existing shared database.

Every owner-linked foreign key should use consistent deletion behavior. Account deletion must be a deliberate workflow with export/retention rules, not an automatic cascade that silently destroys research records.

## 4. Legacy-data migration strategy

### Phase A — inventory and freeze policy
- Enumerate tables and relationships.
- Classify each table as private, public/reference, operational, or derived.
- Record counts and stable checksums before any migration.
- Keep current records unassigned; do not infer their owner from filenames or deployment identity.

### Phase B — additive schema
- Add nullable ownership/classification columns and supporting indexes without rewriting analysis JSON.
- Add users/session tables only after selecting an authentication design.
- Keep schema changes backward-compatible while the single-owner research workflow is still in use.
- Add migration versioning and a tested rollback/backup procedure.

### Phase C — explicit owner assignment
- Provide a one-time, authenticated administrator-only import/claim process.
- Require explicit confirmation of which legacy records belong to the account.
- Preserve an audit log of each assignment, actor, timestamp, and record count.
- Leave ambiguous records unassigned and inaccessible through private account endpoints.

### Phase D — enforce ownership
- Introduce a single dependency that resolves the authenticated user.
- Centralize query helpers that always include owner predicates.
- Add cross-account denial tests for every private resource route.
- Ensure exports, reports, batch endpoints, background jobs, and download URLs enforce the same ownership rule.

### Phase E — production readiness
- Review session security, passwordless/OIDC strategy, CSRF, CORS allowlist, rate limits, upload limits, logging, backup, restore, and incident handling.
- Run migration tests against a copy of the real schema and representative anonymized data.
- Do not migrate or enable public multi-user mode until all tests and operational gates pass.

## 5. Database and hosting decision

SQLite can remain suitable for a controlled single-user research prototype, but it is not automatically a safe multi-instance shared store. Render Free's ephemeral filesystem is not durable and cannot hold production refresh tokens or irreplaceable research data. A durable database/storage design must be selected before public multi-user launch. No paid service is authorized by this design.

## 6. YouTube OAuth dependency

Only after identity, ownership, durable storage, and CSRF/state protections are implemented:
- Request minimal read-only YouTube Analytics scopes.
- Store refresh tokens encrypted with a managed/versioned key.
- Verify the channel identity returned by Google.
- Enforce that every report query is scoped to the connected owner channel.
- Support disconnect and revocation, and redact secrets from logs.
- Keep public video metadata separate from private owner analytics.

## 7. Acceptance criteria

- Anonymous requests cannot read or mutate private research data.
- User A cannot read, update, export, delete, or download User B's records.
- Legacy records remain unassigned until explicitly claimed.
- Public benchmark records are explicitly classified and cannot expose private uploads or owner analytics.
- Migration preserves source hashes, timestamps, original result JSON, and provenance.
- Backups can be verified and restored before migration.
- OAuth remains disabled until all prerequisites pass.

## 8. Explicit non-goals of this draft

This document does not implement authentication, change database schema, assign ownership, enable OAuth, provision infrastructure, or authorize a Production deployment.
