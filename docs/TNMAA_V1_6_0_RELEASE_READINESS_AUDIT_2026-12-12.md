# TNMAA V1.6.0 — Release Readiness Audit
**Audit date:** 2026-12-12  
**Branch:** `fix/lra-ebu-tech3342`  
**Audited commit before this report:** `d2d13cbc2083fc03d7c4c0fb7a013b099dc898d2`

## Executive status

**Release decision: HOLD — Preview only. Do not merge to `main` or deploy to Production.**

The latest Preview deployment completed successfully and the latest GitHub Actions `pytest` job completed successfully. These are positive build and regression signals, but they do not close the security, numerical-validation, persistence, or capacity gates below.

## Deployment verification

| Item | Observed state | Evidence |
|---|---|---|
| Preview service | Live | Render deploy `dep-dcek2hrm6fec73abp540` succeeded for commit `d2d13cbc...` |
| Preview startup | Successful | Uvicorn startup completed; health probe `HEAD /` and external `GET /` returned HTTP 200 |
| GitHub Actions | Passed | Workflow run `48975581276`; job `pytest` completed with conclusion `success` |
| Pull request #1 | Open, draft, not merged | PR head `d2d13cbc...`; base `main` |
| Production | Unchanged | Production remains on commit `50709dfb...`, TNMAA V0.4.4 |

Preview URL: https://tnmaa-v1-5-0-preview.onrender.com  
Production URL: https://tunisianabil-music-audio-analyzer.onrender.com/

## Resource and runtime observations

- Latest returned Preview memory sample: **141,537,280 bytes** (approximately 135 MiB / 27.6% of a 512 MiB limit).
- The sample is a point observation, not a load test, peak-memory guarantee, or capacity certification.
- Render Production event history records multiple `server_failed` events with `oomKilled.memoryLimit = 512Mi` on 2026-12-11.
- No concurrency, large-upload, long-duration audio, or source-separation stress test was established by this audit.

## Release blockers

### 1. Account isolation and API authorization — BLOCKING
- The current API does not establish a verified authenticated user principal for requests.
- Shared SQLite tables contain analyses, jobs, projects, sessions, benchmark data, YouTube snapshots, annotations, and source-separation artifacts without a consistently enforced owner boundary.
- ID-based retrieval, polling, exports, downloads, and linked-resource routes must be checked for ownership on every request.
- Required evidence: two-user integration tests proving user A cannot list, read, mutate, export, poll, compare, or download user B's records by guessing or reusing IDs.

### 2. CORS and browser request protections — BLOCKING
- Current CORS configuration uses wildcard origins.
- Before authenticated sessions are introduced, configure explicit trusted origins and add the appropriate CSRF/session protections for the chosen authentication design.
- Do not treat CORS as an authentication or authorization mechanism.

### 3. True Peak and LRA numerical validation — BLOCKING
- True Peak currently uses a 16x polyphase FIR estimate. It is explicitly not a bit-exact implementation of the illustrative ITU-R BS.1770-5 Annex 2 coefficient set.
- EBU Tech 3341 cases 20–23 and official reference-signal fixtures remain outstanding.
- LRA uses the private `pyloudnorm.Meter._filters` interface; dependency stability and independent reference-corpus validation remain outstanding.
- No completed reanalysis of the six thesis tracks against the user's iZotope Insight 2 measurements is evidenced by this audit.
- Do not describe the meter as certified or fully standards-conformant.

### 4. Storage and recovery — BLOCKING for multi-user production
- The current Render Free service has ephemeral filesystem constraints; local SQLite and uploaded audio cannot be treated as durable production storage.
- A tested durable database and backup destination/recovery procedure are required before promising account persistence.
- No paid database, persistent disk, or other paid resource is authorized by this report.

### 5. Upload and compute resource controls — BLOCKING
- Establish consistent byte, duration, concurrency, queue, and per-user quotas across all audio upload and analysis routes.
- Test chunked uploads and batch processing against aggregate limits, not only per-file limits.
- Source separation and advanced analysis need explicit memory/time budgets and graceful failure behavior.

### 6. Payments and YouTube owner analytics — BLOCKING
- Billing remains disabled; no payment provider is configured and plan quotas are not enforced entitlements.
- Do not accept card details or grant paid entitlements based on client-side state.
- Private channel-owner analytics require a completed OAuth lifecycle, secure durable token storage, owner authorization, and an authorized test channel. Public video metadata must remain distinct from private Studio analytics.

## Required exit criteria before Production

1. Select and implement an authentication/session architecture.
2. Enforce resource ownership in every relevant route and background job.
3. Add automated two-user isolation tests for read/write/export/download/job endpoints.
4. Replace wildcard CORS with an explicit origin allowlist and implement session/CSRF protections appropriate to the architecture.
5. Select durable storage only after explicit cost approval; test backup and restore.
6. Add upload, queue, CPU, memory, and concurrency limits; perform realistic load and OOM-resilience tests.
7. Complete official/independent True Peak and LRA validation and reanalyze the six-track corpus against Insight 2.
8. Keep payments and YouTube OAuth disabled until their independent security and operational gates pass.
9. Re-run the complete CI suite, review the resulting PR, then deploy Production only after explicit release approval.

## Scope and limitations of this audit

This document records deployment metadata, CI status, observed Render events/metrics, and previously inspected source-code risks. It does not itself implement authentication, owner scoping, numerical meter corrections, persistent storage, payment processing, or OAuth. A successful Preview deployment or CI run must not be interpreted as satisfying those release gates.
