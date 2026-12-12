# TNMAA V1.6.0 — Security Gate Before YouTube OAuth

**Status:** Audit findings and mandatory release gates.  
**Branch:** `fix/lra-ebu-tech3342`  
**Scope:** Protecting owner-authorized YouTube analytics and user data.

## 1. Findings from the current code inspection

The current FastAPI application initialization in `backend/main.py` configures CORS with:
`allow_origins=['*']`, `allow_methods=['GET','POST','PATCH','DELETE']`, and `allow_headers=['*']`.

The inspected application setup does not show an authentication middleware or a user/session identity dependency. A targeted review of representative routes also found application-wide endpoints for listing and retrieving analyses, creating and modifying projects/sessions, benchmark data, and uploads, with no per-user ownership dependency visible in those route signatures. This is a targeted code inspection, not an exhaustive line-by-line security audit of every endpoint.

The current `conn()` helper opens the configured SQLite database for the application; the inspected schema does not establish per-user ownership for analyses, projects, sessions, or YouTube metric snapshots. As currently structured, this is a shared application dataset rather than an account-isolated multi-user store.

The application also accepts audio uploads on multiple analysis endpoints. The source-separation route includes a 250 MB limit, but that limit is not evidence of a consistent upload-size, duration, request-rate, or concurrency policy across all upload routes. These controls need a dedicated review before public multi-user exposure.

The current SQLite database is application-wide and local. Render Free storage is ephemeral, so it is not an acceptable durable credential store for refresh tokens.

## 2. Mandatory gates before real OAuth

Do not enable live owner-channel OAuth until all of the following are complete:

1. **Identity and account boundary**
   - Establish a reliable TNMAA user identity/session model.
   - Every connected channel, audio analysis, project, session, benchmark contribution, and analytics observation must have a clearly defined owner or explicitly documented public/shared status.
   - Enforce ownership checks on every read, create, update, export, refresh, disconnect, and deletion operation.
   - No global/default channel connection may be shared between users.
   - Define a migration strategy for existing unowned records before enabling multi-user accounts.

2. **CORS and browser protections**
   - Replace wildcard CORS with an explicit allowlist of deployed TNMAA origins.
   - Do not combine credentialed browser requests with wildcard origins.
   - Validate OAuth state, use secure/HttpOnly/SameSite cookies where appropriate, and apply CSRF protections to state-changing endpoints.
   - Avoid accepting arbitrary redirect targets.

3. **Credential lifecycle**
   - Keep OAuth client secrets and encryption keys in environment secrets, never in source control or frontend code.
   - Encrypt refresh tokens at rest with a versioned key-management design.
   - Redact tokens, authorization codes, client secrets, and sensitive callback query parameters from logs.
   - Implement disconnect/revocation and deletion of stored credentials.

4. **Durability**
   - Do not store live refresh tokens in Render Free ephemeral SQLite.
   - A durable, access-controlled persistence option must be designed and approved before live OAuth is enabled.
   - No paid database, persistent disk, or other paid infrastructure may be provisioned without explicit financial approval.

5. **API and authorization boundaries**
   - Use only read-only YouTube Analytics scopes.
   - Verify the connected channel identity before associating it with a TNMAA account.
   - Never allow a public video URL to be treated as authorization for private analytics.
   - Return explicit unavailable/not-authorized states rather than fabricated values.

6. **Upload and resource-abuse controls**
   - Define consistent maximum bytes, duration, file count, and concurrent analysis limits.
   - Enforce limits while streaming uploads, before full buffering or expensive decoding.
   - Add per-account rate/concurrency quotas and safe temporary-file cleanup.
   - Do not expose unrestricted heavy analysis or source-separation jobs to anonymous public traffic.

7. **Tests**
   - Unit tests: state mismatch, expired state, replay, denied consent, invalid scope, token refresh failure, revocation, and encryption/decryption failure.
   - Authorization tests: user A cannot read, update, export, refresh, or disconnect user B's data/channel.
   - API tests: missing reports, unsupported metrics/dimensions, quota/rate limit, and provider errors.
   - Security tests: CSRF, open redirect, secret leakage in logs, unauthorized callback, upload limits, and resource exhaustion.
   - End-to-end test with a dedicated channel whose owner explicitly grants consent.

## 3. Safe work permitted before the gates pass

- Build OAuth URL/state helpers and callback validation with mocked provider responses.
- Build token encryption interfaces and tests using ephemeral test keys.
- Build disconnected/connected/error UI states without exposing a live connection.
- Build analytics query validation and provenance models using mocked responses.
- Design account ownership and migration without enabling anonymous account creation or live credentials.
- Keep live OAuth routes disabled by default and fail closed when configuration is incomplete.

## 4. Release decision

**Live OAuth: BLOCKED** until identity isolation, CORS/CSRF protections, durable encrypted token storage, consent/revocation lifecycle, upload/resource controls, and end-to-end tests pass.

**Production: unchanged.** This document does not authorize paid infrastructure or a Production deployment.
