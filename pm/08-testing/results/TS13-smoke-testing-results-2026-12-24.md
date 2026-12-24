# TS13 results · Smoke testing

| | |
|---|---|
| Task | [TS13](../TS13-smoke-testing.md) |
| Run | 2026-12-24 |
| Environment | Local Windows computer and GitHub Actions CI. Not online, so nothing ran in production |
| Run by | Claude Code |

## Results

| ID | Check | Result | Evidence |
|---|---|---|---|
| SM-1 | 12 pages (`/`, `/demo`, `/live`, `/trends`, `/corrections`, `/pricing`, `/privacy`, `/terms`, `/contact`, `/sign-in`, `/sign-up`, an unknown path) | Pass: 200 each, page title "Fintech Problem Radar" | local run, 2026-12-24 (Windows, MongoDB local) |
| SM-2 | `/api/health` | Pass, as expected locally | `database: ok`; `degraded` because no sweep has ever run here |
| SM-3 | `/api/public/stats`, `/api/public/recent`, `/api/demo/findings`, `/api/findings` | Pass: 200 each | The local database had no findings, so lists were empty |
| SM-4 | `/api/billing/plans` | Pass | ₹1 monthly and yearly, INR (the defaults) |
| SM-5 | Protected and secret routes refuse | Pass | TS11 API-2, API-3 |

**Totals:** 5 checks; 0 not run or not done.

## Left to do

- Nothing for this component.
