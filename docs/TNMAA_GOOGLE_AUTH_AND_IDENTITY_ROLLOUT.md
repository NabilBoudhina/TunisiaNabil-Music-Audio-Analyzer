# TNMAA Google sign-in and identity migration rollout

This change adds Google OIDC endpoints and a browser sign-in control. It does
not automatically migrate the live database and does not automatically require
authentication on existing API routes.

## Required environment variables

Configure these as secrets in the runtime environment (never commit values):

- `GOOGLE_CLIENT_ID`: OAuth 2.0 web client ID.
- `GOOGLE_CLIENT_SECRET`: OAuth 2.0 web client secret.
- `GOOGLE_REDIRECT_URI`: exact HTTPS callback URL ending in
  `/api/auth/google/callback`.
- `TNMAA_OIDC_ENCRYPTION_KEY`: dedicated Fernet key used only to encrypt
  short-lived OIDC nonce and PKCE verifier values.
- `TNMAA_ALLOWED_ORIGINS`: comma-separated exact HTTPS browser origins. Do
  not use a wildcard.
- `TNMAA_ENFORCE_AUTH`: set to `1` only after identity migrations, sign-in,
  sign-out, owner scoping, and cross-account tests have passed.

The Google OAuth consent must request only `openid email profile`. YouTube
Analytics authorization remains a separate future consent flow; do not add
YouTube scopes to the login request.

## Callback configuration

Register the exact value of `GOOGLE_REDIRECT_URI` in the Google Cloud OAuth
web-client authorized redirect URIs. It must point to the same deployed origin
as the TNMAA API.

## Identity migrations

The migration is deliberately not called by app startup.

1. Stop writes to the target database during the migration window.
2. Make an independent backup and verify that it can be restored.
3. Run a dry run:

   ```bash
   python -m scripts.migrate_identity --database /path/to/analysis.sqlite3 --backup-dir /path/to/backups
   ```

4. Review the report and the backup location.
5. Only then apply:

   ```bash
   python -m scripts.migrate_identity --database /path/to/analysis.sqlite3 --backup-dir /path/to/backups --apply
   ```

The command creates and verifies a pre-migration SQLite backup, checks database
integrity and foreign keys, preserves pre-existing table row counts, and leaves
all historical `owner_user_id` values NULL. It never auto-claims legacy
analyses for the first account.

## API endpoints

- `GET /api/auth/google/start`: starts state/nonce/PKCE-protected Google login.
- `GET /api/auth/google/callback`: consumes the one-time attempt, exchanges
  the code, verifies the ID token and issues an HttpOnly session cookie.
- `GET /api/auth/me`: returns the current account summary.
- `POST /api/auth/logout`: revokes the session and clears cookies; requires
  the double-submit CSRF header.

The auth router returns HTTP 503 until both identity migrations and required
environment variables are present.

## Release gates still required

- Apply and verify owner checks in every private API, child-resource join,
  background job, export and report.
- Verify a user cannot read, modify, delete or export another user's data.
- Decide how an administrator will review and claim historical NULL-owner
  records; do not bulk-assign them.
- Verify durable database and audio/object storage, backup retention and
  restore drills before multi-user production.
- Test login and logout in the actual browser with the exact production
  callback, HTTPS cookies and configured origins.
- Only after these gates should `TNMAA_ENFORCE_AUTH=1` be enabled.

## Current status

The global API gate is implemented as an opt-in switch so that it cannot
silently lock out the existing single-user workspace before the frontend and
ownership rollout are complete. The production database and production
deployment must remain unchanged until the release gates above are verified.
