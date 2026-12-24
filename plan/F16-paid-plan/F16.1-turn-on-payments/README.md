# F16.1 Turn on payments

- **Feature:** [F16 Paid plan](../../F16-paid-plan.md)
- **Priority:** Later
- **Done when:** A test user can pay, gain access, cancel and keep access as promised
- **Depends on:** [F15.2 Add topic alerts](../../F15-saved-findings-and-alerts/F15.2-add-topic-alerts/README.md), [F10.4 Set success targets](../../F10-feedback-and-analytics/F10.4-set-success-targets/README.md)
- **Code:** Change. Main files: routers/billing.py, lib/plans.py, lib/members.py, Pricing.tsx, Account.tsx, razorpay.ts, tests/test_billing.py, docs/payments.md

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F16.1a](F16.1a-decide-the-price-currency-and-what-pro-includes.md) | Decide the price, currency and what Pro includes | Content | To do |
| [F16.1b](F16.1b-set-the-real-prices-and-plan-names-both-plans-are.md) | Set the real prices and plan names; both plans are now 1 rupee | Backend | Done |
| [F16.1c](F16.1c-check-international-payment-tax-and-invoice-needs.md) | Check international payment, tax and invoice needs | Backend | Done |
| [F16.1d](F16.1d-test-payment-success-failure-renewal-cancellation.md) | Test payment success, failure, renewal, cancellation and refund | QA | Done |
