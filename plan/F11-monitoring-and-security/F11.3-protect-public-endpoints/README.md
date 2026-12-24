# F11.3 Protect public endpoints

- **Feature:** [F11 Monitoring and security](../../F11-monitoring-and-security.md)
- **Priority:** Must
- **Done when:** Repeated requests are limited and private data is not exposed
- **Depends on:** [F6.2 Open the findings list](../../F06-public-pages/F6.2-open-the-findings-list/README.md)
- **Code:** New. Main files: routers/findings.py, routers/feedback.py, routers/account.py, lib/sweep.py, backup.py, tests/test_security.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F11.3a](F11.3a-limit-repeated-requests-to-search-vote-report-and.md) | Limit repeated requests to search, vote, report and unsubscribe | Backend | Done |
| [F11.3b](F11.3b-treat-web-page-text-as-untrusted-so-it-cannot.md) | Treat web page text as untrusted so it cannot give the AI instructions | Backend | Done |
| [F11.3c](F11.3c-check-that-admin-routes-reject-signed-out-users.md) | Check that admin routes reject signed-out users and members | QA | Done |
| [F11.3d](F11.3d-set-up-database-backups-and-test-one-restore.md) | Set up database backups and test one restore | DevOps | To do |
