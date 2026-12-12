# TNMAA V1.6.0 — Security Gate Before YouTube OAuth

**Status:** Audit findings and mandatory release gates.  
**Branch:** `fix/lra-ebu-tech3342`  
**Scope:** Protecting owner-authorized YouTube analytics and user data.

## 1. Findings from the current code inspection

The current FastAPI application initialization in `backend/main.py` configures CORS with:
`allow_origins=['*']`, `allow_methods=['GET','POST','PATCH','DELETE']`, and `allow_headers=['*']`.

The inspected application setup does not show an authentication middleware or a user/session identity dependency. This is a finding from the reviewed initialization code, not a claim that every route has been exhaustively audited.

The current SQLite database is application-wide and local. Render Free storage is ephemeral, so it is not an acceptable durable credential store for refresh tokens.

## 2. Mandatory gates before real OAuth

Do not enable live owner-channel OAuth until all of the following are complete:

1. **Identity and account boundary**
   - Establish a reliable TNMAA user identity/session model.
   - Every connected channel and analytics observation must be owned by exactly one authenticated TNMAA account.
   - Enforce ownership checks on every read, refresh, disconnect, and deletion operation.
   - No global/default channel connection may be shared between users.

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

6. **Tests**
   - Unit tests: state mismatch, expired state, replay, denied consent, invalid scope, token refresh failure, revocation, and encryption/decryption failure.
   - Authorization tests: user A cannot read, refresh, export, or disconnect user B's channel.
   - API tests: missing reports, unsupported metrics/dimensions, quota/rate limit, and provider errors.
   - Security tests: CSRF, open redirect, secret leakage in logs, and unauthorized callback.
   - End-to-end test with a dedicated channel whose owner explicitly grants consent.

## 3. Safe work permitted before the gates pass

- Build OAuth URL/state helpers and callback validation with mocked provider responses.
- Build token encryption interfaces and tests using ephemeral test keys.
- Build disconnected/connected/error UI states without exposing a live connection.
- Build analytics query validation and provenance models using mocked responses.
- Keep live OAuth routes disabled by default and fail closed when configuration is incomplete.

## 4. Release decision

**Live OAuth: BLOCKED** until identity isolation, CORS/CSRF protections, durable encrypted token storage, consent/revocation lifecycle, and end-to-end tests pass.

**Production: unchanged.** This document does not authorize paid infrastructure or a Production deployment.
