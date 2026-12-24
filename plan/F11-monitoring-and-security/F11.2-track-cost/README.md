# F11.2 Track cost

- **Feature:** [F11 Monitoring and security](../../F11-monitoring-and-security.md)
- **Priority:** Must
- **Done when:** The admin page shows cost per sweep, and sweeps stop at the spending limit
- **Depends on:** [F3.2 Sweep each category separately](../../F03-sweep-engine/F3.2-sweep-each-category-separately/README.md)
- **Code:** New. Main files: lib/costs.py, lib/sweep.py, routers/admin.py, Admin.tsx

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F11.2a](F11.2a-save-ai-usage-and-searches-for-each-category.md) | Save AI usage and searches for each category | Backend | Done |
| [F11.2b](F11.2b-stop-new-sweeps-when-the-monthly-limit-is-reached.md) | Stop new sweeps when the monthly limit is reached and alert the editor | Backend | Done |
| [F11.2c](F11.2c-show-cost-in-the-sweep-history.md) | Show cost in the sweep history | Frontend | Done |
