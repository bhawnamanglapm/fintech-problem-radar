# TS09 results · Functional testing

| | |
|---|---|
| Task | [TS09](../TS09-functional-testing.md) |
| Run | 2026-12-24 |
| Environment | Local Windows computer and GitHub Actions CI. Not online, so nothing ran in production |
| Run by | Claude Code |

## Results

| ID | Check | Result | Evidence |
|---|---|---|---|
| FT-1 | F2 to F16 feature tests | Pass | CI run 51552695683 on `main` (`e470596`), 2026-12-24 |
| FT-2 | Billing: pay, fail, renew, failed renewal, cancel, refund | Pass | [test_billing](../../../backend/tests/test_billing.py) |
| FT-3 | Real sweep, real email, real payment | Not run | Owner steps |

**Totals:** 3 checks; 1 not run or not done.

## Left to do

- FT-3: Real sweep, real email, real payment (Owner steps)
