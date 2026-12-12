# TNMAA Participation and Pricing Model — V1.6.0

## Purpose

Define three participation paths for TNMAA: Trial, Student, and Professional. This is a product and entitlement proposal, not an active billing integration. No user is charged by this document and no payment provider is configured.

## Plans

| Plan | Intended audience | Commercial model | Proposed access |
|---|---|---|---|
| Trial | First-time visitors evaluating TNMAA | Free, time-limited or usage-limited trial (duration and quota TBD) | Guided access to core audio analysis, a small number of analyses, and sample/demo reports. No bulk processing, advanced exports, or persistent private workspace until account isolation is implemented. |
| Student | University/conservatory students and academic researchers | Reduced educational price; monthly and annual options may be offered | Core analysis, individual song comparison, research-oriented reports, and a modest project quota. Student status verification required; institution and acceptable proof method TBD. |
| Professional | Producers, sound engineers, studios, labels, and music professionals | Standard paid subscription; monthly and annual options | Higher analysis and storage quotas, batch comparison, advanced technical reports, project history, and professional export features, subject to available infrastructure and rights. |

## Entitlements and limits

Do not publish numerical quotas until load testing and the hosting/storage model establish safe limits. Entitlements should be server-enforced, not only hidden or disabled in the frontend.

Each plan should eventually define:
- max_projects
- max_analyses_per_period
- max_file_size_mb
- max_audio_duration_minutes
- max_batch_files
- max_concurrent_jobs
- retention_days
- feature flags for batch comparison, advanced reports, exports, and source separation

Limits must be configurable and versioned. The Trial plan should not expose private multi-user data or bypass authentication. Student and Professional accounts must have the same privacy and ownership protections.

## Participation and payment lifecycle

1. Visitor chooses Trial, Student, or Professional.
2. User creates and verifies an account before private uploads or saved work are enabled.
3. Student applications enter a pending-verification state; access to the discounted tier is granted only after review.
4. Paid plans move through pending_payment, active, past_due, cancelled, and expired states.
5. Payment confirmation must come from a verified provider webhook. Never trust a browser redirect or a client-submitted paid=true flag.
6. Store provider customer/subscription references and transaction status only; do not store card numbers or CVV.
7. Provide invoices/receipts, renewal/cancellation terms, refund policy, and clear renewal pricing before accepting payment.
8. Preserve access to account export and define a retention/deletion policy after cancellation.

## Payment provider decision

Provider is intentionally undecided. Before implementation, compare providers for Tunisia-based merchant eligibility, supported settlement currency, international cards, recurring subscriptions, fees, tax/invoice requirements, webhook signatures, refunds, and compliance. Do not integrate a provider until the merchant account and legal/payment terms are confirmed.

## Security and release dependencies

TNMAA's current V1.6.0 security review identifies missing authentication and per-user ownership checks across API route groups. Therefore:
- Do not activate paid subscriptions or accept real payments until identity, session security, and owner-scoped authorization are implemented and tested.
- Do not treat a plan label as an authorization boundary.
- Enforce quotas in backend endpoints and background workers.
- Ensure analysis jobs, reports, exports, uploaded files, and project records inherit the authenticated owner.
- Add two-user tests proving that one account cannot read, modify, export, or download another account's data.
- Keep legacy records unassigned until an explicit, audited ownership process exists.
- Use verified payment webhooks and idempotent event handling before activating entitlements.

## Decisions still required

The following are deliberately left open rather than invented:
- Trial duration and exact usage quota.
- Student discount percentage, eligibility rules, and verification workflow.
- Professional monthly and annual prices.
- Currency display and settlement currency.
- Whether student/professional plans have monthly and annual billing.
- Payment provider and merchant account.
- Refund, cancellation, tax, and invoice terms.
- Final quotas for projects, audio duration, file size, batch size, and job concurrency.

## Recommended implementation sequence

1. Approve plan definitions and commercial values.
2. Complete authentication and account/data isolation.
3. Add a server-side plan and entitlement model with safe defaults.
4. Enforce quotas in upload, analysis, batch, export, and worker paths.
5. Implement student verification and an admin review audit trail.
6. Integrate one payment provider in test mode; validate signed webhooks and idempotency.
7. Run authorization, quota, cancellation, renewal, refund, and failure-path tests.
8. Enable live billing only after the security and operational release gates pass.

## Current release status

**Proposal only.** No prices are published, no payment provider is connected, no payment is collected, and no plan currently grants extra API permissions. Production remains unchanged.
