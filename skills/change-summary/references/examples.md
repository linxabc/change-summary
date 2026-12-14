# Examples

These are illustrative summaries. Paths and verification results are examples.

## Small

````markdown
## TL;DR
Weekly reports now show dates in the viewer's time zone. A Monday evening entry in Los Angeles no longer shows up as Tuesday.

## Solution
- **Use the viewer's time zone**: Format `row.timestamp` in the browser's time zone so the date doesn't roll over at midnight UTC for viewers elsewhere. (`web/src/reports/WeeklyTable.tsx:48`)

## Verification
- **Passed**: 6 report tests, including Los Angeles at 01:30 UTC, still the previous day locally (`npm test -- WeeklyTable`).
````

## Standard (with diagram)

````markdown
## TL;DR
Checkout retries no longer create a second charge if the payment provider times out after accepting the first request. Orders stay pending until the provider confirms payment.

## Problem
After a 10-second timeout, the job retried with a new request key. The provider treated the retry as a separate charge even if it had already accepted the first request.

## Solution
- **Reuse one charge key**: Send `order-{order.id}-charge` on each attempt so the provider recognizes a retry of the same charge. (`server/payments/charge.py:31`)
- **Wait for payment confirmation**: The checkout job records the request, but only the `charge.succeeded` webhook marks the order paid. Repeated webhooks leave paid orders unchanged. (`server/jobs/checkout.py:58`, `server/webhooks/payments.py:22`, `server/models/order.py:90`)

## Diagram
After a timeout, the checkout job retries with the same key. The provider reuses the charge and confirms it through a webhook; the handler updates the order only if it is still pending.

```mermaid
sequenceDiagram
    participant C as checkout job
    participant S as payment provider
    participant W as webhook handler
    participant O as order
    C->>S: create charge with order key
    S--xC: timeout after 10 s
    C->>S: FIX: retry with same key
    S-->>W: charge.succeeded
    W->>O: NEW: mark paid if still pending
```

## Verification
- **Not verified**: Payment confirmation under production latency.
- **Passed**: 41 payment tests, including retry key reuse and duplicate webhook delivery (`pytest server/tests/payments -q`).

## Risks & follow-ups
- The order page must show “Processing payment” while the order is pending. This change doesn't refund existing duplicate charges.
````
