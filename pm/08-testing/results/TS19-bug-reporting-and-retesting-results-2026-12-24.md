# TS19 results · Bug reporting and retesting

| | |
|---|---|
| Task | [TS19](../TS19-bug-reporting-and-retesting.md) |
| Run | 2026-12-24 |
| Environment | Local Windows computer and GitHub Actions CI. Not online, so nothing ran in production |
| Run by | Claude Code |

## Results

| ID | Check | Result | Evidence |
|---|---|---|---|
| BUG-001 | `/billing/verify` was broken since F1.6: two models shared the name `VerifyIn` | Fixed and retested | Commit `76df90e`; guard test `test_every_model_name_is_used_once` |
| OBS-01 | The browser journeys took 22 minutes locally against 35 seconds in CI on the same code | Open: not a product bug; cause not investigated | Local run, 2026-12-24 |
| OBS-02 | One 1.1 MB JavaScript file | Open: a possible slow first load on phones | TS14 PF-5 |

**Totals:** 3 checks; 0 not run or not done.

## Left to do

- OBS-01: The browser journeys took 22 minutes locally against 35 seconds in CI on the same code (Local run, 2026-12-24)
- OBS-02: One 1.1 MB JavaScript file (TS14 PF-5)
