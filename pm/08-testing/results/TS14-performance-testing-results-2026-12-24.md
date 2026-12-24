# TS14 results · Performance testing

| | |
|---|---|
| Task | [TS14](../TS14-performance-testing.md) |
| Run | 2026-12-24 |
| Environment | Local Windows computer and GitHub Actions CI. Not online, so nothing ran in production |
| Run by | Claude Code |

## Results

| ID | Check | Result | Evidence |
|---|---|---|---|
| PF-1 | `/` (the built page) | Median 3.5 ms, 95th 26.8 ms | local run, 2026-12-24 (Windows, MongoDB local), 50 requests |
| PF-2 | `/api/health` | Median 4.8 ms, 95th 25.9 ms | local run, 2026-12-24 (Windows, MongoDB local) |
| PF-3 | `/api/public/stats` | Median 11.1 ms, 95th 33.4 ms | local run, 2026-12-24 (Windows, MongoDB local) |
| PF-4 | `/api/demo/findings`, `/api/findings` (empty) | Median 6.7 and 6.5 ms | local run, 2026-12-24 (Windows, MongoDB local) |
| PF-5 | JavaScript bundle size | 1.1 MB in one file (uncompressed); the build warns about chunks over 500 kB | `yarn build`, 2026-12-24 |
| PF-6 | A sweep's run time | Not run | Needs a real sweep |

**Totals:** 6 checks; 1 not run or not done.

## Left to do

- PF-6: A sweep's run time (Needs a real sweep)
