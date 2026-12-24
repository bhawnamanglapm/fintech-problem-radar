# TS03 results · Test scenarios

| | |
|---|---|
| Task | [TS03](../TS03-test-scenarios.md) |
| Run | 2026-12-24 |
| Environment | Local Windows computer and GitHub Actions CI. Not online, so nothing ran in production |
| Run by | Claude Code |

## Results

| ID | Check | Result | Evidence |
|---|---|---|---|
| SC-1 | A visitor browses, filters, opens a finding and its source | Pass | CI run 51552695683 on `main` (`e470596`), 2026-12-24 |
| SC-2 | A subscriber signs up, consents, sets preferences, unsubscribes and deletes the account | Pass | CI run 51552695683 on `main` (`e470596`), 2026-12-24 |
| SC-3 | An editor approves, edits and withdraws a finding (under 5 minutes) | Pass | CI run 51552695683 on `main` (`e470596`), 2026-12-24 |
| SC-4 | An editor links findings; readers see the problem history | Pass | CI run 51552695683 on `main` (`e470596`), 2026-12-24 |
| SC-5 | A reader copies and downloads a PRD draft | Pass | CI run 51552695683 on `main` (`e470596`), 2026-12-24 |
| SC-6 | A reader saves a finding and turns an alert on and off | Pass | CI run 51552695683 on `main` (`e470596`), 2026-12-24 |
| SC-7 | A real sweep fills the board | Not run | Needs an AI key and a spending limit (F1.4c) |

**Totals:** 7 checks; 1 not run or not done.

## Left to do

- SC-7: A real sweep fills the board (Needs an AI key and a spending limit (F1.4c))
