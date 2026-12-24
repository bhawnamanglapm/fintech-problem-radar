# F16 Paid plan

**Goal:** Charge only after people return regularly  
**Priority:** Later

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## [F16.1 Turn on payments](F16-paid-plan/F16.1-turn-on-payments/README.md)

- **Done when:** A test user can pay, gain access, cancel and keep access as promised
- **Depends on:** F15.2, F10.4
- **Code:** Change. Main files: routers/billing.py, lib/plans.py, lib/members.py, Pricing.tsx, Account.tsx, razorpay.ts, tests/test_billing.py, docs/payments.md

- [ ] **[F16.1a](F16-paid-plan/F16.1-turn-on-payments/F16.1a-decide-the-price-currency-and-what-pro-includes.md)** Decide the price, currency and what Pro includes (Content)
- [x] **[F16.1b](F16-paid-plan/F16.1-turn-on-payments/F16.1b-set-the-real-prices-and-plan-names-both-plans-are.md)** Set the real prices and plan names; both plans are now 1 rupee (Backend)
- [x] **[F16.1c](F16-paid-plan/F16.1-turn-on-payments/F16.1c-check-international-payment-tax-and-invoice-needs.md)** Check international payment, tax and invoice needs (Backend)
- [x] **[F16.1d](F16-paid-plan/F16.1-turn-on-payments/F16.1d-test-payment-success-failure-renewal-cancellation.md)** Test payment success, failure, renewal, cancellation and refund (QA)
