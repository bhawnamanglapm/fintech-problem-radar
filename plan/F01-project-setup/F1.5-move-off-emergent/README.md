# F1.5 Move off Emergent

- **Feature:** [F1 Project setup](../../F01-project-setup.md)
- **Priority:** Must
- **Done when:** Email sends through Resend and GitHub Actions runs the scheduled sweep, with no Emergent service or key
- **Depends on:** [F1.4 Run the app locally for real](../../F01-project-setup/F1.4-run-the-app-locally-for-real/README.md)
- **Code:** Change. Main files: backend/emailer.py, tests/test_emailer.py, send_test_email.py, .github/workflows/scheduled-sweep.yml, routers/admin.py, vite.config.ts, package.json, backend/.env.example, README.md

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F1.5a](F1.5a-choose-hosting-for-an-always-on-python-backend.md) | Choose hosting for an always-on Python backend and a hosted MongoDB: Render (one web service) and a MongoDB Atlas free cluster, Singapore | DevOps | Done |
| [F1.5b](F1.5b-switch-emailer-py-to-resend.md) | Switch emailer.py to Resend | Backend | Done |
| [F1.5c](F1.5c-add-a-github-actions-schedule-that-calls-api-cron.md) | Add a GitHub Actions schedule that calls /api/cron/sweep with WEBHOOK_CRON_SECRET | DevOps | Done |
| [F1.5d](F1.5d-remove-emergent-email-key-integration-proxy-url.md) | Remove EMERGENT_EMAIL_KEY, INTEGRATION_PROXY_URL, the .emergent folder and Emergent's frontend dev plugins; update .env.example and the README | Backend | Done |
| [F1.5e](F1.5e-verify-a-sending-domain-in-resend-once-the-app.md) | Verify a sending domain in Resend once the app has its own domain (with F1.3d), then set EMAIL_FROM to an address on it, so email reaches everyone and not only your Resend account | DevOps | To do |
