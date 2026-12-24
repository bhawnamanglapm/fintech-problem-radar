# TS07 · Integration testing

| | |
|---|---|
| Component | Integration testing |
| Who | Claude |
| Status | Partly done |
| Depends on | TS06 |

## What it means here

The app with its database, and with fakes for the AI, Resend and Razorpay.

## In place today

- Tests run against a real MongoDB and a running backend
- Fakes for the AI, email and Razorpay; a guard blocks any request that leaves the computer

## Gaps

- No test against the real Anthropic, Resend, Google or Razorpay (all need keys or money)

## Done when

Each outside service is tried once for real, in test mode where it has one.

## Results

Latest run: [TS07 results, 2026-12-24](results/TS07-integration-testing-results-2026-12-24.md).

