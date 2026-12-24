# F9.2 Simplify unsubscribe

- **Feature:** [F9 Accounts and privacy](../../F09-accounts-and-privacy.md)
- **Priority:** Must
- **Done when:** One click stops the email without signing in
- **Depends on:** [F9.1 Add email consent](../../F09-accounts-and-privacy/F9.1-add-email-consent/README.md)
- **Code:** Reuse. Main files: backend/lib/consent.py, backend/routers/account.py, frontend/src/pages/Misc.tsx, backend/lib/digest.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F9.2a](F9.2a-confirm-the-existing-unsubscribe-link-still-works.md) | Confirm the existing unsubscribe link still works | QA | Done |
| [F9.2b](F9.2b-record-the-withdrawal-of-consent.md) | Record the withdrawal of consent | Backend | Done |
| [F9.2c](F9.2c-add-a-link-to-change-preferences-instead.md) | Add a link to change preferences instead | Frontend | Done |
