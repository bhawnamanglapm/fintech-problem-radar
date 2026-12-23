# F1.3 Create the fintech environment

- **Feature:** [F1 Project setup](../../F01-project-setup.md)
- **Priority:** Must
- **Done when:** The fintech app runs on its own address with its own database and keys
- **Depends on:** [F1.5 Move off Emergent](../../F01-project-setup/F1.5-move-off-emergent/README.md)
- **Code:** New. Main files: render.yaml, .python-version, server.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F1.3a](F1.3a-create-the-fintech-deployment-and-its-own.md) | Create the fintech deployment and its own database (DB_NAME) | DevOps | In progress |
| [F1.3b](F1.3b-set-keys-for-ai-resend-google-sign-in-and-the.md) | Set keys for AI, Resend, Google sign-in and the scheduled job; keep them out of the repo | DevOps | In progress |
| [F1.3c](F1.3c-set-cors-origins-to-the-real-site-address-instead.md) | Set CORS_ORIGINS to the real site address instead of * | DevOps | Done |
| [F1.3d](F1.3d-connect-the-web-address-onrender-com-for-now-a.md) | Connect the web address (onrender.com for now; a custom domain later) | DevOps | In progress |
