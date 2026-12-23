# F1.5 Move off Emergent

- **Feature:** [F1 Project setup](../../F01-project-setup.md)
- **Priority:** Must
- **Done when:** Email sends and the scheduled sweep runs with no Emergent service or key
- **Depends on:** [F1.4 Run the app locally for real](../../F01-project-setup/F1.4-run-the-app-locally-for-real/README.md)
- **Code:** Change. Main files: backend/emailer.py, .emergent/crons.yml, backend/.env.example, README.md

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F1.5a](F1.5a-choose-where-to-host-the-app-and-its-database.md) | Choose where to host the app and its database | DevOps | To do |
| [F1.5b](F1.5b-choose-an-email-provider-and-switch-emailer-py-to.md) | Choose an email provider and switch emailer.py to it | Backend | To do |
| [F1.5c](F1.5c-choose-a-scheduler-that-calls-api-cron-sweep-with.md) | Choose a scheduler that calls /api/cron/sweep with WEBHOOK_CRON_SECRET | DevOps | To do |
| [F1.5d](F1.5d-remove-emergent-email-key-integration-proxy-url.md) | Remove EMERGENT_EMAIL_KEY, INTEGRATION_PROXY_URL and the .emergent folder; update .env.example and the README | Backend | To do |
