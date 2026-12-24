# Data and metrics

> **Stage 7 of 8.** From `backend/lib/db.py`, `backend/lib/metrics.py` and [metrics.md](../../docs/metrics.md) on
> 2026-12-24. **No real data exists yet:** the app is not online.

## Where the data lives

Everything is in one MongoDB database (`DB_NAME`). Records made on a developer's computer are kept apart from the
live site's.

| Area | Collections | Kept |
| --- | --- | --- |
| Findings | `findings`, `problem_groups`, `finding_reviews` (who changed what, when, why), `error_reports` | Until withdrawn or deleted by an editor; history kept |
| Sweeps and cost | `sweeps`, `alerts`, `cron_runs`, `config` | Not expired |
| Email | `digest_runs`, `digest_sends`, `sent_findings`, `email_events` | `email_events` 7 days; the rest not expired |
| Readers | `users` (email, role, preferences, consent history, plan), `saved_views`, `saved_findings`, `votes` | Until the account is deleted, which removes them (F9.3) |
| Sign-in | `sessions`, `login_tokens`, `oauth_states`, `auth_hits` | Each row deleted when it expires |
| Analytics | `events` | About 13 months (395 days); deleted with the account |
| Payments | `subscriptions`, `webhook_events` | Kept; payment records may have to be kept for accounting (privacy page) |

### Events

`page_viewed`, `sign_up_started`, `account_confirmed`, `preferences_saved`, `finding_clicked`, `vote`,
`prd_exported` and `unsubscribe` ([metrics.md](../../docs/metrics.md#events-recorded)).

- **Consent.** An event is tied to a browser or account only when the person allowed analytics.
- **Paths.** Only the path is stored, never the query string.

## How each KPI is computed

| KPI | Computed from | Where it shows |
| --- | --- | --- |
| KPI-01 to KPI-04 (quality) | `backend/quality/score.py` against hand labels in `quality/set.csv` | Script output ([quality-test-set.md](../../docs/quality-test-set.md)) |
| KPI-05 (freshness) | The source check before saving (F4.1) | Findings held back, with reasons, on the review screen |
| KPI-06 (corrections) | `finding_reviews` with a correction note | `/corrections` |
| KPI-07 (time to withdraw) | The editor browser test's timer | CI log |
| KPI-08 (sweep failures) | `sweeps` and `alerts` | `/admin` |
| KPI-09 (AI cost) | Tokens and searches per call, priced by `lib/costs.py` | `/admin`, per sweep and per month |
| KPI-11 to KPI-17 (engagement) | `events`, `users`, `votes` and consent history, per Monday-to-Sunday UTC week | `/admin` metrics table, last 8 weeks |
| KPI-18 (PRD exports) | `events` with `prd_exported` | Event counts |
| KPI-19 (paying members) | `users.subscription.status` | `/admin` members list marks each Pro member; no total |

## Rules for the data

- **Public pages** never receive the editor's fields (check reasons, review notes) (F2.2).
- **No email tracking:** no tracking images or links, and no opens or clicks measured.
- **Source page text** read by the claim check is not stored (README).
- **Tests write their own tagged records** and remove them afterwards.

## What isn't measured

- Email opens and clicks: on purpose.
- Readers who don't allow analytics, beyond page views.
- Whether a reader acted on a finding outside the site.
- Revenue: payments are off.
- A total of paying members (KPI-19): the admin page marks each Pro member but gives no count.

## Measurement plan

| When | Measure | Who |
| --- | --- | --- |
| After the first real sweeps | KPI-09 cost per sweep; then set `MONTHLY_AI_LIMIT_USD` | Owner |
| After the first 50 findings | KPI-01 to KPI-04 on the labelled set | Owner labels, script scores |
| Weekly from the beta | KPI-11 to KPI-17 | Admin page |
| Before switching payments on | KPI-12 against the F10.4b threshold | Owner |
