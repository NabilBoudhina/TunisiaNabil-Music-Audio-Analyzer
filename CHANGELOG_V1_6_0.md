# TNMAA V1.6.0 — YouTube Automation & Owner Analytics (Development)

**Release status:** Development in progress. This is not a stable production release.

## Product direction
- Separate public YouTube video metadata analysis from private channel-owner analytics.
- Public video URLs may resolve only public fields exposed by official YouTube interfaces.
- Private CTR, watch time, average view duration, and audience-retention reports require explicit channel-owner authorization through Google OAuth and API eligibility.
- Audio measurements continue to require an independently supplied, authorized audio file. A YouTube URL is not treated as permission to download audio.

## Documentation added
- `docs/TNMAA_AUTOMATED_PUBLIC_YOUTUBE_POLICY_V1_6_0.md`
- `docs/TNMAA_YOUTUBE_OWNER_OAUTH_INTEGRATION_PLAN_V1_6_0.md`

## Version alignment
- Application backend version marker: `1.6.0`
- Repository version marker: `VERSION.txt = 1.6.0`
- Main interface title/header: `v1.6.0`

## Not implemented / release blockers
- Live Google OAuth authorization and callback.
- Secure durable storage for refresh tokens.
- Live YouTube Analytics API queries.
- Production channel connection UI and disconnect lifecycle.
- End-to-end tests using a dedicated authorized test channel.
- Public release validation.

## Deployment and infrastructure
- Development branch: `fix/lra-ebu-tech3342`
- Preview service only; production must remain unchanged until all regression, security, persistence, and memory gates pass.
- No paid Render services, persistent disk, or database resources are authorized by this changelog.
