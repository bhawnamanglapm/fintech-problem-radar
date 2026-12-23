# F5.2 Build the review API

- **Feature:** [F5 Editor review](../../F05-editor-review.md)
- **Priority:** Must
- **Done when:** Only an admin can change a status, and each change is recorded
- **Depends on:** [F5.1 Show only published findings](../../F05-editor-review/F5.1-show-only-published-findings/README.md), [F4.3 Flag sensitive items](../../F04-ai-quality-checks/F4.3-flag-sensitive-items/README.md), [F1.6 Replace Clerk with the app's own sign-in](../../F01-project-setup/F1.6-replace-clerk-with-the-app-s-own-sign-in/README.md)
- **Code:** New. Main files: backend/routers/review.py, models/schemas.py, lib/db.py, tests/test_review.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F5.2a](F5.2a-list-pending-items-with-the-source-check-result.md) | List pending items with the source, check result and reason | Backend | Done |
| [F5.2b](F5.2b-add-approve-edit-reject-and-withdraw-actions.md) | Add approve, edit, reject and withdraw actions | Backend | Done |
| [F5.2c](F5.2c-save-who-changed-what-when-and-why.md) | Save who changed what, when and why | Backend | Done |
