# RAID log: risks, assumptions, issues, dependencies

> **Stage 4 of 8.** State on 2026-12-24. Each row cites where it comes from. "Owner" means a step only the owner can
> take. Roadmap links are by `RM-` ID.

## Risks

| ID | Risk | Effect | Safeguard today | Still open | Source |
| --- | --- | --- | --- | --- | --- |
| R-01 | A finding makes a wrong claim about a named company | Harm to the company and to trust in the radar | Fraud, breach, insolvency and misconduct claims never publish on their own; source and claim checks; public corrections; withdraw in minutes | The checks are not measured on real findings (RM-07) | F4.3, F5.4, [release.md](../../docs/release.md) |
| R-02 | AI spend runs away | Costs above plan | `MONTHLY_AI_LIMIT_USD` ($30 by default) stops new sweeps; visitors never start an AI call | The Claude Console limit is the owner's step (RM-02). The last sweep of a month can overshoot by one sweep | [operations.md](../../docs/operations.md) |
| R-03 | One AI vendor finds everything | No new findings while Anthropic refuses calls | A failed category is retried once and the others still save; failure alerts reach editors | No second provider | F3.2, F11.1 |
| R-04 | Resend's free plan allows 100 emails a day | Sign-in links and the daily email compete for them | A run that hits the limit stops; people it missed get the next run | A paid Resend plan once readers grow | [README](../../README.md#email-resend) |
| R-05 | Regulators restrict automated access | Regulation findings link to news instead of the regulator; checks skip a site | RBI and MAS findings link to news reports until they agree; the FCA's site is never opened | Requests not sent (RM-10) | [link-permission-requests.md](../../docs/link-permission-requests.md) |
| R-06 | Render's free plan sleeps after 15 minutes | A sweep running when it sleeps is stopped and marked failed | Failure alerts | A $7-a-month plan stays on (Render's pricing page, December 2026) | [README](../../README.md#put-it-online-render-and-mongodb-atlas) |
| R-07 | The free Atlas cluster pauses after 30 days with no connections; 512 MB | The app can't read or write | Daily sweeps keep it connected | Size not measured | [README](../../README.md#put-it-online-render-and-mongodb-atlas) |
| R-08 | GitHub turns off schedules in a public repository after 60 days with no activity | Sweeps and emails stop | A missing sweep raises an editor alert | Turn back on from the Actions tab | [README](../../README.md#scheduled-sweep-and-daily-email-github-actions), F11.1 |
| R-09 | The legal pages have not been reviewed | A promise or a gap in them could be wrong | Marked as drafts | Legal review (RM-11) | F9.4a |
| R-10 | GST and tax duties are not confirmed | Charging could break tax rules | No GST charged while not registered; payments off by default | A CA's answer ([payments.md](../../docs/payments.md)) | F16.1c |
| R-11 | Razorpay webhooks are late, repeated or lost | Access wrong after cancel or renewal | Repeats ignored; a late event can't reopen an ended plan; Pro ends on its recorded date anyway | Real Razorpay test-mode run (owner) | `routers/billing.py`, [test_billing.py](../../backend/tests/test_billing.py) |
| R-12 | The repository is public | A committed key would leak | `.env` is never committed; keys are asked for by Render, not stored in `render.yaml` | Owner discipline | [README](../../README.md) |
| R-13 | `main` is not protected | A failing change can still be merged or pushed | CI runs on every push and pull request | Branch protection (RM-06) | [release.md](../../docs/release.md) |

## Assumptions

Product assumptions are `DSC-01` to `DSC-07` in the [discovery log](../01-discovery/discovery-log.md#assumptions-and-their-evidence).
These are planning assumptions.

| ID | Assumption | Status | Source |
| --- | --- | --- | --- |
| A-01 | A month of daily sweeps costs less than $30 | **Not measured.** $30 is "a starting value, not a measured cost" | [operations.md](../../docs/operations.md) |
| A-02 | Hosting costs $7 a month on Render once it must stay on; Atlas and Resend start free | From the providers' pages as read in December 2026; not billed yet | [README](../../README.md) |
| A-03 | Three hours between sweep and email is enough for review | Not tested with real volume | [README](../../README.md#scheduled-sweep-and-daily-email-github-actions) |
| A-04 | Pro stays on while Razorpay retries a failed renewal (about 3 days) | Built; the owner may choose otherwise | [payments.md](../../docs/payments.md) |

## Issues

| ID | Issue | Blocks | Next step |
| --- | --- | --- | --- |
| I-01 | No real sweep has run | Every quality KPI | RM-02 |
| I-02 | The app is not online | Users, usage KPIs, smoke and production tests | RM-01 |
| I-03 | The 50-finding quality set is not labelled | KPI-01 to KPI-04 | RM-07 |

## Dependencies

| ID | Supplier | For | Plan |
| --- | --- | --- | --- |
| D-01 | Anthropic (Claude API) | Sweeps, claim checks, problem links | Pay as you go, with a limit |
| D-02 | Render | Hosting | Free, then $7 a month |
| D-03 | MongoDB Atlas | Database | Free cluster |
| D-04 | Resend | Email | Free, 100 a day |
| D-05 | GitHub Actions | Schedule and CI | Free for public repositories |
| D-06 | Google | "Continue with Google" | Optional |
| D-07 | Razorpay | Payments | Off until F16.1a |
