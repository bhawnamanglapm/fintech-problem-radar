# F2.1 Switch to the fintech categories

- **Feature:** [F2 Finding data model](../../F02-finding-data-model.md)
- **Priority:** Must
- **Done when:** Only customer_pain, regulation, outage and industry are accepted and shown
- **Depends on:** [F1.4 Run the app locally for real](../../F01-project-setup/F1.4-run-the-app-locally-for-real/README.md)
- **Code:** Change. Main files: schemas.py, digest.py, findings.py, sweep.py, seed.py, tests/test_categories.py, types.ts, constants.ts, TrendsCharts.tsx

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F2.1a](F2.1a-replace-the-travel-categories-in-the-fixed.md) | Replace the travel categories in the fixed Category type with the four fintech ones | Backend | Done |
| [F2.1b](F2.1b-change-the-daily-trends-response-from-fixed.md) | Change the daily trends response from fixed category fields to a category-to-count map | Backend | Done |
| [F2.1c](F2.1c-update-types-badges-and-trend-charts-for-the.md) | Update types, badges and trend charts for the fintech categories | Frontend | Done |
