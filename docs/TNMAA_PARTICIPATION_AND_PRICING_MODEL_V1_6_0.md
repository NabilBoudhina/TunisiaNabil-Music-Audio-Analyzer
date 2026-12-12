# TNMAA Participation and Pricing Model — V1.6.0

## Purpose and approval status

The following commercial structure and price points are approved as the proposed TNMAA launch prices. They are product decisions, not an active billing integration. No user is charged by this document and no payment provider is configured. Prices are fixed display prices in USD and EUR; they are not daily currency conversions.

## Approved plans and prices

| Plan | Monthly USD | Monthly EUR | Annual USD | Annual EUR | Audience |
|---|---:|---:|---:|---:|---|
| Trial | Free | Free | Free | Free | First-time visitors evaluating TNMAA |
| Student | $4.99 | €4.49 | $49.99 | €44.99 | University/conservatory students and academic researchers |
| Professional | $15.99 | €14.99 | $159.99 | €149.99 | Producers, sound engineers, studios, labels, and music professionals |

Annual prices are paid once per year. They are discounted compared with twelve monthly payments. Display the selected currency consistently at checkout and in invoices; do not silently convert or change a user's agreed subscription price mid-term.

## Proposed plan access and quotas

### Trial — Free
- Seven-day trial, no bank card required to start.
- Three audio analyses during the trial.
- Basic indicators: Integrated LUFS, RMS, True Peak, and LRA.
- One reference-song comparison.
- Limited sample/demo report.
- No bulk processing or advanced exports.

### Student
- 30 audio analyses per billing month (proposed quota; validate under load before activation).
- Core audio analysis and song comparison.
- Research-oriented reports and PDF/CSV export.
- Musicological/research features that are available in the deployed product.
- Student status verification required; institution and acceptable proof method to be defined.

### Professional
- 120 audio analyses per billing month (proposed quota; validate under load before activation).
- Batch comparison against one reference song, subject to tested limits.
- Advanced technical reports and available loudness, frequency, dynamics, and stereo analysis features.
- Project history and data export, subject to storage and rights constraints.
- Priority job scheduling only if the hosting infrastructure can safely support it.

Numerical paid-plan quotas and feature entitlements are proposed launch targets, not yet enabled backend limits. Do not advertise or enforce them until they are implemented server-side and validated with load/resource tests. File-size, duration, batch-size, concurrency, and retention limits must be set from measured infrastructure capacity rather than guessed.

## Currency and checkout

- Initial international display currencies: USD and EUR.
- Let the customer select the currency before checkout; keep that currency for the subscription term where the payment provider supports it.
- A Tunisia-local TND price list may be added as a separate market decision; do not derive it automatically from USD/EUR without an approved local price.
- Before selecting a provider, confirm Tunisia-based merchant eligibility, settlement currency, support for international cards and recurring payments, fees, refunds, invoices/tax handling, webhook signatures, and compliance.
- Provider remains undecided until merchant eligibility and terms are confirmed.

## Participation and payment lifecycle

1. Visitor chooses Trial, Student, or Professional.
2. User creates and verifies an account before private uploads or saved work are enabled.
3. Trial starts without a card; enforce the seven-day and three-analysis limits on the server.
4. Student applications enter pending verification; discounted access is granted only after review.
5. Paid plans move through pending_payment, active, past_due, cancelled, and expired states.
6. Activate or renew a paid entitlement only after a verified payment-provider webhook. Never trust a browser redirect or a client-submitted paid=true flag.
7. Store provider customer/subscription references and transaction status only; do not store card numbers or CVV.
8. Present renewal price, billing interval, cancellation terms, refund policy, and receipts/invoices clearly before payment.
9. Define account export and data retention/deletion behavior after cancellation.

## Security and release dependencies

TNMAA's current V1.6.0 security review identifies missing authentication and per-user ownership checks across API route groups. Therefore:
- Do not activate paid subscriptions or accept real payments until identity, session security, and owner-scoped authorization are implemented and tested.
- Do not treat a plan label as an authorization boundary.
- Enforce plan entitlements and quotas in backend endpoints and background workers, not only in the frontend.
- Ensure analysis jobs, reports, exports, uploaded files, and project records inherit the authenticated owner.
- Add two-user tests proving that one account cannot read, modify, export, or download another account's data.
- Keep legacy records unassigned until an explicit, audited ownership process exists.
- Use verified payment webhooks and idempotent event handling before activating entitlements.
- Do not promise persistent storage or unlimited processing while the current hosting tier has ephemeral storage and constrained memory.

## Decisions still required

- Student eligibility criteria, verification evidence, and review workflow.
- Whether annual subscriptions are billed upfront or via an installment arrangement (default proposal: billed upfront once per year).
- Payment provider and merchant account.
- Local TND price list, if needed.
- Tax, invoice, refund, cancellation, and renewal terms.
- Final file-size, duration, batch-size, concurrency, storage, and retention limits.
- Which advanced features are stable enough to include in the Professional tier at launch.

## Recommended implementation sequence

1. Implement authentication and account/data isolation.
2. Add a server-side plan and entitlement model with safe defaults.
3. Enforce quotas in upload, analysis, batch, export, and worker paths; test resource limits.
4. Implement student verification and an admin review audit trail.
5. Select an eligible payment provider and integrate in test mode; validate signed webhooks and idempotency.
6. Run authorization, quota, trial-expiry, cancellation, renewal, refund, and payment-failure tests.
7. Enable live billing only after the security and operational release gates pass.

## Current release status

**Approved pricing proposal; implementation pending.** The prices above are the agreed proposed launch prices, but no payment provider is connected, no payment is collected, and no plan currently grants extra API permissions. Production remains unchanged.
