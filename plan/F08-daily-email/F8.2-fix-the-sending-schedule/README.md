# F8.2 Fix the sending schedule

- **Feature:** [F8 Daily email](../../F08-daily-email.md)
- **Priority:** Must
- **Done when:** Each subscriber gets no more than one email per day, even if the job runs twice
- **Depends on:** [F8.1 Rewrite the email](../../F08-daily-email/F8.1-rewrite-the-email/README.md), [F1.5 Move off Emergent](../../F01-project-setup/F1.5-move-off-emergent/README.md)
- **Code:** Change. Main files: backend/lib/digest.py, routers/admin.py, .github/workflows/scheduled-sweep.yml, .github/workflows/daily-email.yml

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F8.2a](F8.2a-set-one-sweep-a-day.md) | Set one sweep a day | DevOps | Done |
| [F8.2b](F8.2b-update-the-send-slot-logic-today-free-users-get.md) | Update the send-slot logic: today free users get email only from the first UTC slot, so a new job time could send nothing | Backend | Done |
| [F8.2c](F8.2c-leave-review-time-between-the-sweep-and-the-email.md) | Leave review time between the sweep and the email | Backend | Done |
