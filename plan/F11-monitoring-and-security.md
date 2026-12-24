# F11 Monitoring and security

**Goal:** Know quickly when something breaks  
**Priority:** Must

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## [F11.1 Add failure alerts](F11-monitoring-and-security/F11.1-add-failure-alerts/README.md)

- **Done when:** A failed or empty sweep reaches the editor before the daily email goes out
- **Depends on:** F3.2, F8.3
- **Code:** New. Main files: lib/monitoring.py, lib/sweep.py, lib/digest.py, server.py

- [x] **[F11.1a](F11-monitoring-and-security/F11.1-add-failure-alerts/F11.1a-send-an-alert-for-a-failed-sweep-a-failed.md)** Send an alert for a failed sweep, a failed category, zero findings or a failed email run (DevOps)
- [x] **[F11.1b](F11-monitoring-and-security/F11.1-add-failure-alerts/F11.1b-add-a-health-check-that-covers-the-database-and.md)** Add a health check that covers the database and last sweep time (Backend)

## [F11.2 Track cost](F11-monitoring-and-security/F11.2-track-cost/README.md)

- **Done when:** The admin page shows cost per sweep, and sweeps stop at the spending limit
- **Depends on:** F3.2
- **Code:** New. Main files: lib/costs.py, lib/sweep.py, routers/admin.py, Admin.tsx

- [x] **[F11.2a](F11-monitoring-and-security/F11.2-track-cost/F11.2a-save-ai-usage-and-searches-for-each-category.md)** Save AI usage and searches for each category (Backend)
- [x] **[F11.2b](F11-monitoring-and-security/F11.2-track-cost/F11.2b-stop-new-sweeps-when-the-monthly-limit-is-reached.md)** Stop new sweeps when the monthly limit is reached and alert the editor (Backend)
- [x] **[F11.2c](F11-monitoring-and-security/F11.2-track-cost/F11.2c-show-cost-in-the-sweep-history.md)** Show cost in the sweep history (Frontend)

## [F11.3 Protect public endpoints](F11-monitoring-and-security/F11.3-protect-public-endpoints/README.md)

- **Done when:** Repeated requests are limited and private data is not exposed
- **Depends on:** F6.2
- **Code:** New. Main files: routers/findings.py, routers/feedback.py, routers/account.py, lib/sweep.py, backup.py, tests/test_security.py

- [x] **[F11.3a](F11-monitoring-and-security/F11.3-protect-public-endpoints/F11.3a-limit-repeated-requests-to-search-vote-report-and.md)** Limit repeated requests to search, vote, report and unsubscribe (Backend)
- [x] **[F11.3b](F11-monitoring-and-security/F11.3-protect-public-endpoints/F11.3b-treat-web-page-text-as-untrusted-so-it-cannot.md)** Treat web page text as untrusted so it cannot give the AI instructions (Backend)
- [x] **[F11.3c](F11-monitoring-and-security/F11.3-protect-public-endpoints/F11.3c-check-that-admin-routes-reject-signed-out-users.md)** Check that admin routes reject signed-out users and members (QA)
- [ ] **[F11.3d](F11-monitoring-and-security/F11.3-protect-public-endpoints/F11.3d-set-up-database-backups-and-test-one-restore.md)** Set up database backups and test one restore (DevOps)
