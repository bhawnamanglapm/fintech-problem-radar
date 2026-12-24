# Post-launch plan

> **Stage 5 of 8. A plan.** Nothing has launched yet.

## Hypercare: the first 30 days

| When | What the owner does | Where |
| --- | --- | --- |
| Every morning, before 03:30 UTC | Clear the review queue; read editor alerts | `/admin/review`, `/admin` |
| Every morning | Check yesterday's sweep cost against the monthly limit | `/admin` |
| Weekly | Read the metrics table; read error reports and corrections | `/admin`, `/corrections` |
| Weekly | Score a sample of published findings against their sources | `backend/quality/` scripts ([quality-test-set.md](../../docs/quality-test-set.md)) |

## Support

Readers write to `CONTACT_EMAIL` (the contact page) or use **Report an error** on a finding. Error reports appear on
the review screen.

## Incident severity

| Level | Example | Response |
| --- | --- | --- |
| S1 | A sensitive or false claim about a named company is public | Withdraw within 5 minutes (KPI-07); publish a correction note |
| S2 | The sweep or the daily email failed | The editor alert arrives first; re-run, or let the catch-up run send |
| S3 | A page is broken after a release | Roll back on Render, then revert ([release.md](../../docs/release.md)) |
| S4 | A wrong detail in a finding | Edit it with a correction note |

## KPI triggers

| Signal | Action |
| --- | --- |
| Published accuracy under 95% on a weekly sample | Hold more findings for review; re-score models (F4.4c) |
| Monthly AI cost near the limit | Lower `SWEEP_SEARCHES_PER_CATEGORY`, or raise the limit on purpose |
| Unsubscribes rising week on week | Read error reports and votes for the cause |

## What to build next

Only from beta feedback and the metrics. The backlog has no open build tasks after F17. New ideas go into
`docs/backlog.xlsx` first.

## Lessons so far

- **Untested code had a live bug.** Billing had no tests, and `/billing/verify` had been broken since F1.6. Billing
  now has 11 tests, and a guard test catches duplicate model names.
- **Outside rules shape the design.** Regulators' terms and email consent changed what the product can link and
  send (R-05, F15.2).
- **Keep spending gates separate from building.** Everything was built and tested without one paid call. The paid
  steps are listed for the owner.
