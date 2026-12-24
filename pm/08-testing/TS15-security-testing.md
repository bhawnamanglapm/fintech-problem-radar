# TS15 · Security testing

| | |
|---|---|
| Component | Security testing |
| Who | Claude |
| Status | Partly done |
| Depends on | TS11 |

## What it means here

Limits, refusals and secrets.

## In place today

- [test_security](../../backend/tests/test_security.py), [test_auth](../../backend/tests/test_auth.py) (request limits, sessions)
- Tests can't reach the internet

## Gaps

- No outside security review
- The scan below covers the current files only, not the git history

## Done when

An outside review before taking payments.

## Results

Latest run: [TS15 results, 2026-12-24](results/TS15-security-testing-results-2026-12-24.md).

