# TNMAA YouTube Owner Analytics OAuth Integration Plan

**Status:** Approved implementation direction; design and release gates only.  
**Target branch:** `fix/lra-ebu-tech3342`  
**Product version target:** V1.6.0 (not yet released).  
**Infrastructure constraint:** Render Free; no paid services, persistent disk, or database provisioning authorized.

## 1. Two complementary YouTube modes

TNMAA will expose two clearly separated workflows:

1. **Public video analysis:** resolve a public YouTube URL and retrieve only public metadata/counters that the official API exposes. Audio analysis still requires an authorized audio file supplied independently.
2. **Owner Analytics connection:** a channel owner voluntarily authorizes TNMAA through Google OAuth 2.0. Only this mode may request private channel/video analytics, subject to Google's scopes, API access, report availability, and account permissions.

A public URL, channel name, or video ID is never sufficient authorization to read private Studio metrics. Do not infer CTR, watch time, or retention from public counters or acoustic features.

## 2. Least-privilege authorization

- Use the Google OAuth 2.0 web-server authorization-code flow.
- Request only the read-only YouTube Analytics scope needed for approved reports: `https://www.googleapis.com/auth/yt-analytics.readonly`.
- Do not request upload, edit, delete, or channel-management scopes.
- Do not request the YouTube Data API scope unless a separately documented feature proves it is required.
- Validate the OAuth `state` value on callback; use short-lived, single-use state bound to the initiating browser session.
- Use HTTPS redirect URIs only in deployed environments. Keep local development redirect URIs separate.
- Never collect or store Google passwords. The owner authenticates on Google's own consent screen.
- Provide clear consent copy explaining the data categories, purpose, retention, and disconnect/revocation behavior.

## 3. OAuth lifecycle and security requirements

1. User selects **Connect YouTube channel**.
2. Backend creates a cryptographically random, expiring, single-use state value and redirects to Google's authorization endpoint.
3. Google returns an authorization code and state to the registered callback.
4. Backend validates state, exchanges the code server-side, and obtains the granted scopes and token expiry.
5. Backend verifies the connected Google/YouTube channel identity using an authorized supported endpoint before associating the connection with a TNMAA account.
6. Store access and refresh tokens only after encryption with an application-managed key held in Render environment secrets. Never put tokens, authorization codes, client secrets, or raw callback URLs containing codes in logs.
7. Refresh access tokens server-side when required; handle revoked, expired, invalid-scope, and re-consent cases safely.
8. Provide **Disconnect YouTube**. On disconnect, revoke the grant where supported, delete stored tokens and connection metadata, and stop scheduled/manual data retrieval.
9. Support Google's token revocation and user deletion requests. Keep an audit record that contains event/time/status only, never token material.

Required configuration (names are placeholders until configured in the Google Cloud project):
- `GOOGLE_OAUTH_CLIENT_ID`
- `GOOGLE_OAUTH_CLIENT_SECRET`
- `GOOGLE_OAUTH_REDIRECT_URI`
- `TNMAA_OAUTH_ENCRYPTION_KEY`

Secrets must be configured outside source control. No real credentials belong in this repository, frontend code, commits, screenshots, or logs.

## 4. Data model and provenance

Keep owner analytics separate from public YouTube snapshots and from audio-derived measurements. The implementation should add dedicated records for:
- channel connection: provider channel identifier, display label, granted scopes, connected/updated timestamps, status;
- encrypted credential material: ciphertext, nonce/version, token expiry, refresh status;
- owner analytics observations: channel/video identifier, metric name, metric value, dimensions/date range, retrieval timestamp, API/report identifier, connection reference, availability/error status.

Every metric must preserve:
- source class = `owner_authorized_youtube_analytics`;
- retrieval timestamp and requested date range;
- video/channel identity;
- API metric and dimensions used;
- missing-data or permission status.

Do not overwrite historical observations silently. Avoid storing more personal data than the research purpose requires. Never store viewer-level identities or individual viewer records.

## 5. Metrics and report behavior

Subject to API availability and report compatibility, investigate:
- thumbnail impressions and impressions click-through rate;
- estimated minutes watched;
- average view duration;
- average percentage viewed;
- audience-retention curve metrics and relative-retention performance;
- other channel/video aggregates only when explicitly justified.

Metric names, dimensions, filters, date ranges, and compatibility must be validated against the current official YouTube Analytics API documentation before implementation. Audience-retention reporting may have per-video query constraints; design retrieval accordingly rather than assuming one bulk query can return every video.

Reports must distinguish:
- **Measured from audio**;
- **Retrieved public**;
- **Retrieved with owner authorization**;
- **Calculated**;
- **Statistical association**;
- **Unavailable / not authorized**.

No data should be fabricated when a report is unavailable, a channel is not authorized, a video is ineligible, or the API returns no rows. Do not interpret correlation as causation.

## 6. Current repository and deployment constraints

The inspected backend currently uses FastAPI and SQLite. Existing YouTube-related tables store public/legacy snapshot, traffic, campaign, and retention data; the default workflow still has legacy CSV parsing modules. The current requirements file does not include a Google OAuth client library. No OAuth implementation, Google credentials, token encryption layer, or durable owner-connection store has been verified.

Render Free uses ephemeral local storage. Therefore, storing refresh tokens in the current SQLite database would risk losing connections on service restart, redeploy, or spin-down. An encryption key alone does not solve durability. Do not enable real owner OAuth connections in production until a durable, access-controlled storage design is available and approved. Do not add paid infrastructure or a persistent disk without explicit financial approval.

A safe development sequence may implement and test OAuth state handling, callback validation, token encryption interfaces, mocked Google responses, and UI states without real credentials or production user tokens. Live OAuth must remain disabled until the storage and security release gates below pass.

## 7. Implementation sequence

### Phase A — safe foundations
- inspect and document existing authentication/session model before adding user-specific connections;
- define OAuth configuration validation and fail-closed behavior;
- implement state generation, expiry, one-time use, and callback validation;
- define a token-encryption interface with key rotation/versioning;
- add mocked unit tests for success, state mismatch, replay, expired state, denied consent, invalid scopes, refresh failure, and revocation;
- ensure logs redact secrets and tokens.

### Phase B — API integration
- implement authorization URL and callback using server-side code exchange;
- verify channel identity and granted scope;
- implement read-only analytics query service with strict metric/dimension validation;
- add rate-limit handling, bounded retries, caching, and per-video retention retrieval;
- preserve provenance and missing-data states.

### Phase C — product UI
- show Public Video Analysis separately from Connect Owner Channel;
- show channel identity and granted read-only scope after successful connection;
- allow explicit disconnect and show connection status;
- show owner metrics only for videos/channels accessible through that connection;
- never imply that a public URL grants private analytics access.

### Phase D — release validation
- Google OAuth consent-screen and API configuration reviewed;
- durable encrypted token storage and key management verified;
- privacy notice, retention policy, deletion/disconnect process, and security review completed;
- tests cover CSRF/state replay, token leakage, authorization boundaries, revoked grants, API errors, rate limits, and missing reports;
- end-to-end OAuth tested with a dedicated test channel;
- Render Preview startup, memory use, and data persistence verified;
- Production release remains separate and requires all gates to pass.

## 8. Official documentation

- YouTube Analytics API: https://developers.google.com/youtube/analytics
- YouTube Analytics API authorization: https://developers.google.com/youtube/analytics/guides/authorization
- YouTube Reporting API: https://developers.google.com/youtube/reporting
- Google OAuth 2.0 for web server applications: https://developers.google.com/identity/protocols/oauth2/web-server
- OAuth 2.0 scopes for Google APIs: https://developers.google.com/identity/protocols/oauth2/scopes

## 9. Explicit non-goals

This plan does not claim that OAuth has been implemented or tested, does not contain real Google credentials, does not enable access to another creator's private analytics without their consent, does not download audio from YouTube, and does not authorize paid infrastructure.
