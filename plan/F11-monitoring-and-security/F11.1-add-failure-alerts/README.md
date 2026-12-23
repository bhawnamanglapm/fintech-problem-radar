# F11.1 Add failure alerts

- **Feature:** [F11 Monitoring and security](../../F11-monitoring-and-security.md)
- **Priority:** Must
- **Done when:** A failed or empty sweep reaches the editor before the daily email goes out
- **Depends on:** [F3.2 Sweep each market separately](../../F03-sweep-engine/F3.2-sweep-each-market-separately/README.md), [F8.3 Handle email failures](../../F08-daily-email/F8.3-handle-email-failures/README.md)
- **Code:** New. Main files: sweep.py, digest.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F11.1a](F11.1a-send-an-alert-for-a-failed-sweep-a-failed-market.md) | Send an alert for a failed sweep, a failed market, zero findings or a failed email run | DevOps | To do |
| [F11.1b](F11.1b-add-a-health-check-that-covers-the-database-and.md) | Add a health check that covers the database and last sweep time | Backend | To do |
