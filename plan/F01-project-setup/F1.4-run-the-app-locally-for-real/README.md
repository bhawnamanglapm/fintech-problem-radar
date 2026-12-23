# F1.4 Run the app locally for real

- **Feature:** [F1 Project setup](../../F01-project-setup.md)
- **Priority:** Must
- **Done when:** setup.cmd finishes on Windows, the backend starts, and one real sweep saves findings
- **Depends on:** None
- **Code:** Change. Main files: setup.cmd, backend/.env, backend/requirements.txt, backend/requirements-dev.txt, backend/lib/sweep.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F1.4a](F1.4a-install-the-tools-and-run-setup-cmd-on-windows.md) | Install the tools and run setup.cmd on Windows; fix anything it stops on | DevOps | Done |
| [F1.4b](F1.4b-start-the-backend-and-check-that-http-localhost.md) | Start the backend and check that http://localhost:8001/docs opens | QA | Done |
| [F1.4c](F1.4c-set-a-spending-limit-in-claude-console-then-run.md) | Set a spending limit in Claude Console, then run one real sweep through /api/cron/sweep and check the findings saved | AI | To do |
| [F1.4d](F1.4d-remove-python-packages-the-app-does-not-import.md) | Remove Python packages the app does not import from requirements.txt | Backend | Done |
