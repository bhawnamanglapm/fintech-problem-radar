# TS11 results · API testing

| | |
|---|---|
| Task | [TS11](../TS11-api-testing.md) |
| Run | 2026-12-24 |
| Environment | Local Windows computer and GitHub Actions CI. Not online, so nothing ran in production |
| Run by | Claude Code |

## Results

| ID | Check | Result | Evidence |
|---|---|---|---|
| API-1 | Backend route tests | Pass | CI run 51552695683 on `main` (`e470596`), 2026-12-24 |
| API-2 | Protected routes without sign-in: `/api/me`, `/api/admin/sweeps`, `/api/admin/metrics`, `/api/admin/spend`, `/api/admin/review/count` | Pass: 401 each | local run, 2026-12-24 (Windows, MongoDB local) |
| API-3 | `POST /api/cron/sweep` without the secret | Pass: 401 | local run, 2026-12-24 (Windows, MongoDB local) |
| API-4 | A finding that doesn't exist | Pass: 404 | local run, 2026-12-24 (Windows, MongoDB local) |

**Totals:** 4 checks; 0 not run or not done.

## Left to do

- Nothing for this component.
