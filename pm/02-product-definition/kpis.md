# KPI catalogue

Every KPI below has a definition in code or docs. **No KPI has a measured value yet,** because the app is not
online and no real sweep has run. Targets are written only where the repository already sets one. The rest are
marked **OWNER INPUT NEEDED** (F10.4a).

## Product quality (goal G1)

| ID | KPI | Definition | Target | Source | Current |
| --- | --- | --- | --- | --- | --- |
| KPI-01 | Published accuracy | Of findings the claim check would let through, the share a person labelled as matching the source | 95% or more | [quality-test-set.md](../../docs/quality-test-set.md) | Not measured (F4.4a) |
| KPI-02 | Links open | Labelled findings whose link opened | All | [quality-test-set.md](../../docs/quality-test-set.md) | Not measured |
| KPI-03 | Missed sensitive | Sensitive findings neither the AI nor the word list flagged | None | [quality-test-set.md](../../docs/quality-test-set.md) | Not measured |
| KPI-04 | Wrongly held | Good findings sent to review (editor work) | As few as possible | [quality-test-set.md](../../docs/quality-test-set.md) | Not measured |
| KPI-05 | Freshness | Published findings with a dead link or a date over 14 days old | None | REQ-F4.1 | Enforced by the check; tested offline |
| KPI-06 | Corrections | Published findings corrected or withdrawn, per week | OWNER INPUT NEEDED | `/corrections`, finding history (F5.4) | Not measured |

## Control and reliability (goals G2 and G8)

| ID | KPI | Definition | Target | Source | Current |
| --- | --- | --- | --- | --- | --- |
| KPI-07 | Time to withdraw | From opening the review page to the finding gone from the public API | Under 5 minutes | [release.md](../../docs/release.md) | 3.3 s scripted (2026-12-24) |
| KPI-08 | Sweeps without an unnoticed failure | Scheduled sweeps in a row with no failure the editor didn't hear about | 3 in a row | F12.4a | Not run (not online) |
| KPI-09 | AI cost per sweep | Tokens plus searches, priced by `lib/costs.py` | OWNER INPUT NEEDED; the monthly limit defaults to $30 | [operations.md](../../docs/operations.md) | Not measured |
| KPI-10 | Release checks | CI's Tests and build job on `main` | Pass | [release.md](../../docs/release.md) | Pass: 683 backend tests, 6 journeys (run 51552695683, 2026-12-24) |

## Engagement and learning (goals G3 to G7)

The definitions are in [metrics.md](../../docs/metrics.md) and `backend/lib/metrics.py`, shown weekly on the admin page.

| ID | KPI | Target |
| --- | --- | --- |
| KPI-11 | Weekly active readers (with analytics consent) | OWNER INPUT NEEDED |
| KPI-12 | Return rate, week on week | OWNER INPUT NEEDED; also the payment gate (F10.4b) |
| KPI-13 | Page views | OWNER INPUT NEEDED |
| KPI-14 | New accounts | OWNER INPUT NEEDED |
| KPI-15 | Activation: email on, or a vote, within 7 days | OWNER INPUT NEEDED |
| KPI-16 | Useful votes and useful rate | OWNER INPUT NEEDED |
| KPI-17 | Unsubscribes | OWNER INPUT NEEDED |
| KPI-18 | PRD drafts exported (`prd_exported`) | OWNER INPUT NEEDED |

**Current values:** Not measured for all of them, because there are no users yet.

## Revenue (goal G9)

| ID | KPI | Definition | Target |
| --- | --- | --- | --- |
| KPI-19 | Paying members | Accounts whose subscription is `authenticated`, `active` or `pending` | OWNER INPUT NEEDED |
| KPI-20 | Payment gate | The return rate, held for some number of weeks, that switches the paid plan on | OWNER INPUT NEEDED (F10.4b) |

**What ₹1 means.** At the ₹1 test price, revenue cannot cover any running cost. The price is not a target; it is
there to test the payment flow ([payments.md](../../docs/payments.md)).
