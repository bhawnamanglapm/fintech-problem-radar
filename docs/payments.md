# Payments (F16)

How Pro billing works, what it is set by, the decisions that are yours, and what the payment, tax and invoice rules
say. Each fact below links to its source. Where no source was read, this page says so.

## What is built

| Situation | What happens |
| --- | --- |
| Someone pays | Razorpay's checkout signature is checked on the server. Pro starts straight away. |
| The payment fails or the checkout is closed | Nothing changes. No Pro is given. |
| A renewal is charged | The `subscription.charged` webhook keeps Pro on and records when the new period ends. |
| A renewal charge fails | Razorpay retries. Pro stays on during the retries (status `pending`) and stops if they all fail (status `halted`). |
| Someone cancels a running plan | Renewals stop. Pro stays on until the end of the period already paid for (`cancel_at_cycle_end`). The account page shows the end date. |
| Someone cancels before the first period starts, or after a failed renewal | It stops now, because no paid period is running. |
| The `cancelled` webhook is late or lost | Pro still ends at the recorded end date. |
| A webhook arrives twice or out of order | It is counted once (by `x-razorpay-event-id`). A late event never turns an ended plan back on. |
| A refund | It is made in the Razorpay dashboard. It is logged but does not change Pro. To end access as well, cancel the subscription. |

Tests: `backend/tests/test_billing.py` covers each row against a fake Razorpay. No real payment is made.

## Settings (on the server)

| Setting | What it does | Default |
| --- | --- | --- |
| `PRO_MONTHLY_PAISE`, `PRO_YEARLY_PAISE` | Price in whole paise (₹199 = `19900`). Less than 100 is ignored. | `100` (₹1) |
| `PRO_MONTHLY_NAME`, `PRO_YEARLY_NAME` | Plan name on Razorpay's checkout. | "Fintech Problem Radar Pro — monthly / yearly" |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` | Your Razorpay keys. Use test-mode keys first. | empty: payments off |
| `PRO_GATE` | `on` makes the live board, finding pages and full trends Pro only. | `off` |

The pricing page, the checkout and the account page all read the same price settings. A new price applies to new
subscribers only: people already subscribed keep the Razorpay plan they bought. The currency is INR (see below).

## F16.1a: decisions for you

None of these were made for you.

1. **The price** of the monthly and yearly plans. Both are ₹1 now, for testing.
2. **What Pro includes.** The pricing table lists the live board, search, filters, saved views, alerts, saved
   findings, finding pages and full trends as Pro. You may want some of these free.
3. **Grace on a failed renewal.** Pro now stays on while Razorpay retries (about 3 days for cards and UPI). Say if
   it should stop at the first failure instead.
4. **Refund policy.** For example, no refunds, or refunds within some number of days. It goes in the terms.
5. **Whether to sell outside India,** and in which currency. This depends on the tax and Razorpay points below.
6. **GST registration,** after checking with a chartered accountant. The pricing page says "No GST charged". That
   must change if you register.

## F16.1c: payment, tax and invoice findings

### Razorpay

- **Cancelling.** `cancel_at_cycle_end: true` cancels at the end of the current billing cycle. The default (`false`)
  cancels now. A cycle-end cancel fails for subscriptions that are still `created` or `authenticated`. That is why
  those stop now. ([Cancel a subscription](https://razorpay.com/docs/api/payments/subscriptions/cancel-subscription/))
- **Failed renewals.** A failed charge moves the subscription to `pending`. Cards and UPI are retried once a day on
  the next three days, then it moves to `halted`.
  ([Payment retries](https://razorpay.com/docs/payments/subscriptions/payment-retries/))
- **Webhooks.**
  - They "may not always" arrive in order.
  - Delivery is at least once, so the same event can come more than once. Use `x-razorpay-event-id` to tell repeats
    apart.
  - Failed deliveries are retried for 24 hours.
  - The signature is an HMAC-SHA256 of the raw body, made with the webhook secret.
  - Sources: [Webhooks: best practices](https://razorpay.com/docs/webhooks/best-practices/),
    [Validate and test](https://razorpay.com/docs/webhooks/validate-test/).
- **Refunds.**
  - Refund webhooks are `refund.created`, `refund.processed`, `refund.failed` and `refund.speed_changed`.
  - Normal refunds are not possible for a payment more than 6 months old.
  - The pages read do not say that a refund cancels a subscription.
  - Sources: [Refund webhooks](https://razorpay.com/docs/webhooks/refunds/),
    [Refunds](https://razorpay.com/docs/payments/refunds/).
- **Invoices.** Razorpay says invoices are generated automatically for every billing cycle. Whether these meet GST
  tax-invoice rules was not checked. ([Subscriptions](https://razorpay.com/docs/payments/subscriptions/))
- **Other currencies.**
  - Subscriptions can charge in Razorpay's supported currencies, but only cards support international currencies.
    UPI and eMandate are INR only.
  - Settlements to your account are always in INR.
  - Source: [Subscriptions FAQs](https://razorpay.com/docs/payments/subscriptions/faqs/).
- **International payments** need a separate activation with documents:
  - PAN, GSTIN if GST-registered, address proof and video KYC.
  - Razorpay's page says registered businesses with a valid website can accept foreign cards, while "individuals"
    must use PayPal or international bank transfer. Check which one you count as.
  - Source: [International payments](https://razorpay.com/docs/payments/payments/international-payments/).

### GST

**Sources and their limits.** These points come from the text of the CGST Act, 2017
([PDF](https://gstcouncil.gov.in/sites/default/files/2024-04/annexure-3_cgst-act_2017.pdf)) and the IGST Act, 2017
([PDF](https://gstcouncil.gov.in/sites/default/files/2024-03/annexure-5-igst-act_2017.pdf)), as published by the GST
Council. Later amendments, notifications and exemptions were **not** checked, and no CBIC FAQ could be read. Treat
this as a list of questions for a chartered accountant, not as advice.

- **Registration threshold.** A supplier must register if aggregate turnover in a financial year exceeds ₹20 lakh, or
  ₹10 lakh from a special category State (CGST s.22(1)).
- **Compulsory registration.** Section 24 makes some people register whatever their turnover. The list includes:
  - "persons making any inter-State taxable supply" (s.24(i));
  - foreign suppliers of online information and database access or retrieval services to Indian customers who are
    not GST-registered (s.24(xi)).

  **Ask a CA:** whether selling to buyers in other States brings you under s.24(i), or whether a later exemption
  applies.
- **Collecting GST.** Someone who is not registered "shall not collect" any amount as tax (CGST s.32(1)). This
  matches "No GST charged" on the pricing page.
- **Invoices once registered.** A registered supplier of taxable services must issue a tax invoice (CGST s.31(2)).
- **OIDAR.** "Online information and database access or retrieval services" includes "providing data or information,
  retrievable or otherwise, to any person in electronic form through a computer network" (IGST s.2(17)(iv)).
  **Ask a CA:** whether Pro falls under this.
- **Export of services.** A sale abroad is an export of services only if all five conditions in IGST s.2(6) hold.
  One of them is that payment is received "in convertible foreign exchange". Exports are zero-rated (IGST s.16(1)),
  and a registered supplier can export under bond or a Letter of Undertaking without paying integrated tax
  (s.16(3)(a)).

  **Ask a CA:** whether a foreign card payment that Razorpay settles in INR meets that condition.

## F16.1d: testing with real Razorpay (your step)

The automated tests use a fake Razorpay. Before going live, run the same journey once in Razorpay **test mode**:

1. Set test-mode keys and a webhook secret on a staging server.
2. Point a test-mode webhook at `/api/razorpay/webhook`, with the subscription and refund events.
3. Pay with one of Razorpay's published test cards, then cancel, and refund from the dashboard.

Do the same with live keys and a small real payment only when you decide to.
