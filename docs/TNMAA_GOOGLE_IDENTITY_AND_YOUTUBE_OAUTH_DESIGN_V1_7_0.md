# TNMAA v1.7.0 — Google Identity and YouTube Authorization Design

**Status:** Architecture decision recorded; design only. No live Google OAuth is enabled.
**Selected identity provider:** Google Sign-In (OpenID Connect).
**Branch:** `feature/ebu-relative-musical-comparison`

## 1. Decision

TNMAA will use Google as its identity provider for user sign-in.

The stable external identity key is the verified Google OpenID Connect `sub` claim, namespaced by issuer. Email is a contact/display attribute, not the account's primary key. A verified email address may change; the Google subject identifier is the durable account-linking key.

Minimum sign-in claims/scopes:
- `openid`
- `email`
- `profile`

The backend must validate the ID token signature against Google's published signing keys and validate issuer, audience, expiry, nonce, and verified-email policy. The frontend must never decide identity based on an unverified email or client-supplied user ID.

## 2. Sign-in and YouTube Analytics are separate grants

Google Sign-In proves who is signing in to TNMAA. It does **not** grant access to private YouTube Studio / YouTube Analytics owner reports.

A user who later chooses to connect a YouTube channel must complete a separate, explicit OAuth consent flow with the minimum read-only YouTube Analytics scopes required by the exact report features. Channel authorization must:
- use a distinct OAuth state/nonce and callback lifecycle;
- verify the returned channel/account identity;
- bind the connection to the authenticated TNMAA user;
- never be inferred from a public video URL or Google Sign-In alone;
- support disconnect and provider-side revocation;
- keep public YouTube Data API metadata separate from private owner-authorized Analytics data.

No YouTube channel access is requested during ordinary TNMAA sign-in.

## 3. Session model

Preferred browser session design:
- server-side opaque session identifier with high entropy;
- store only a cryptographic hash of the session identifier;
- cookies marked `Secure`, `HttpOnly`, and an appropriate `SameSite` policy;
- rotate the session after sign-in and privilege changes;
- enforce expiry, revocation, and logout;
- CSRF tokens / origin checks for state-changing cookie-authenticated requests;
- exact redirect URI allowlist and exact TNMAA frontend origin allowlist;
- no wildcard CORS with credentialed requests.

Do not store Google ID tokens, access tokens, refresh tokens, or session secrets in browser localStorage.

## 4. Data ownership

Every private resource must resolve to one authenticated TNMAA user and be queried with an owner predicate. This includes:
- audio analyses and uploads;
- analysis jobs, worker checkpoints, and generated artifacts;
- projects, sessions, and their linked analyses;
- private benchmark contributions and annotations;
- YouTube connections, Studio snapshots, campaign reports, retention, traffic-source data;
- PDF/CSV exports, stems, and download endpoints.

Parent-child relationships must verify ownership at both ends. Comparing, linking, exporting, or downloading records owned by another account must be denied.

Public reference corpus records must be explicitly classified as public/shared. Do not expose a private analysis merely because it is linked to a benchmark record.

## 5. Legacy single-workspace data

Existing rows without an owner are **legacy-unassigned**. Never silently assign all records to the first Google account that signs in.

Before account access is enabled:
1. Back up the database and verify restore.
2. Inventory tables, row counts, relationships, file paths, and hashes.
3. Add versioned, additive ownership/classification migrations.
4. Provide an explicit owner-claim process restricted to the administrator/research owner.
5. Record actor, timestamp, scope, and record count in an audit log.
6. Leave ambiguous rows unassigned and inaccessible through private account routes.
7. Preserve original analysis JSON, timestamps, source hashes, and research provenance.

For the current research deployment, Nabil's legacy corpus must be assigned only through an explicit verified owner-claim operation after Google identity has been validated. This document does not perform that claim.

## 6. Secrets, tokens, and persistence

- OAuth client secret and signing/encryption keys are environment secrets, never frontend variables or repository files.
- Encrypt YouTube refresh tokens at rest using a versioned encryption/key-management design.
- Redact authorization codes, cookies, ID/access/refresh tokens, client secrets, and sensitive callback query parameters from logs.
- Implement token rotation, refresh failure handling, revocation, disconnect, and deletion.
- Do not persist live credentials in Render Free's ephemeral filesystem or SQLite.
- No paid database, persistent disk, or external secret service may be provisioned without explicit financial approval.

## 7. Fail-closed rollout

Until identity isolation, owner-scoped access, CSRF/CORS, durable encrypted credential storage, migration/backup/restore, upload/resource limits, and cross-account tests pass:
- Google sign-in routes remain disabled;
- YouTube owner Analytics OAuth remains disabled;
- anonymous multi-user access remains disabled;
- existing Production remains unchanged.

Safe preparatory work may include mocked OIDC validation tests, schema design, UI states, and authorization tests using synthetic users. Live credentials must not be requested or stored during this phase.

## 8. Required tests

### Google OIDC
- valid token, invalid signature, unknown key, wrong issuer, wrong audience;
- expired token, invalid/missing nonce, unverified email;
- state mismatch, expired state, replay, denied consent;
- exact redirect URI and origin validation;
- session rotation, expiry, revocation, logout, CSRF;
- no token/secret leakage in logs.

### Account isolation
Using synthetic User A and User B:
- anonymous cannot access private data;
- A can access A's records;
- A cannot read, update, delete, compare, link, export, download, or disconnect B's resources;
- background jobs and generated files preserve the initiating owner's identity;
- legacy-unassigned records are inaccessible until explicitly claimed.

### YouTube owner authorization
- Google Sign-In alone cannot access owner analytics;
- channel connection is bound to the current TNMAA user;
- user cannot query a channel connected to another user;
- revoked/expired grants fail closed;
- public video metadata remains separate from private owner reports.

## 9. Release criteria

This is an architecture decision, not an implementation or security certification. Live Google Sign-In and YouTube Analytics connection may be enabled only after the tests and operational gates above pass, and after the durable persistence decision is approved.
