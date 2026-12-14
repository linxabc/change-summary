# Examples

## Small

````markdown
## TL;DR
Dates in the weekly report now show in the viewer's timezone instead of the server's, so US users no longer see Monday's data labeled as Tuesday.

## Solution
Format timestamps on the client with the browser's timezone instead of on the server.

- **`web/src/reports/WeeklyTable.tsx:48`**: replaced the server-formatted `row.dateLabel` with `formatDate(row.timestamp, Intl.DateTimeFormat().resolvedOptions().timeZone)` → the server runs in UTC, so its labels were a day ahead for anyone west of UTC after 4 PM.

## Verification
- `npm test -- WeeklyTable`: 6 passed, including a new case for `America/Los_Angeles` at 23:30 UTC.
````

## Standard (with diagram)

````markdown
## TL;DR
Checkout no longer double-charges when the payment provider is slow: retries now reuse one idempotency key, and the order is marked paid only from the webhook.

## Problem
When Stripe took longer than our 10 s client timeout, `createCharge` threw, the job queue retried, and each retry sent a new charge request with a fresh idempotency key. Stripe treated them as separate charges. About 0.3% of orders last week were charged twice.

## Solution
Make the charge request idempotent per order and move the "paid" transition to the webhook, so retries are safe and the order state has a single writer.

- **`server/payments/charge.py:31`**: idempotency key is now `f"order-{order.id}-charge"` instead of `uuid4()` → Stripe deduplicates every retry for the same order.
- **`server/jobs/checkout.py:58`**: the job no longer sets `order.status = "paid"`; it only records `charge_requested_at` → avoids marking paid on a request that may still fail.
- **`server/webhooks/stripe.py:22`, `server/models/order.py:90`**: new `charge.succeeded` handler calls `order.mark_paid()`, which ignores orders already paid → the webhook is the single source of truth and is safe to receive twice.

```diff
-    idempotency_key=str(uuid4()),
+    idempotency_key=f"order-{order.id}-charge",
```

## Diagram
```mermaid
sequenceDiagram
    participant Q as Job queue
    participant C as checkout job
    participant S as Stripe
    participant W as Stripe webhook handler
    participant DB as orders table
    Q->>C: run(order_id)
    C->>S: create charge (FIX: key = order-ID-charge)
    S--xC: timeout after 10 s
    Q->>C: retry
    C->>S: create charge (same key, deduplicated)
    S-->>W: charge.succeeded
    W->>DB: NEW: mark_paid() (no-op if already paid)
```

## Verification
- `pytest server/tests/payments -q`: 41 passed, including new `test_retry_reuses_idempotency_key` and `test_webhook_mark_paid_is_idempotent`.
- Replayed a timed-out charge against Stripe test mode with `stripe trigger charge.succeeded`: one charge, order paid once.
- Not verified: behavior under real production latency.

## Risks & follow-ups
- Orders now stay in `pending` until the webhook arrives (usually < 2 s). The order page should show "Processing payment" instead of an error during that window.
- Existing double-charged orders from last week still need refunds; tracked separately.
````
