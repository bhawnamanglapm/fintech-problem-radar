# F9.3 Add account deletion

- **Feature:** [F9 Accounts and privacy](../../F09-accounts-and-privacy.md)
- **Priority:** Must
- **Done when:** Deleting an account removes the person's data and sign-in records
- **Depends on:** [F9.1 Add email consent](../../F09-accounts-and-privacy/F9.1-add-email-consent/README.md)
- **Code:** New. Main files: backend/lib/account_data.py, backend/routers/account.py, frontend/src/pages/Account.tsx, backend/tests/test_privacy.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F9.3a](F9.3a-delete-the-profile-preferences-votes-and-saved.md) | Delete the profile, preferences, votes and saved views | Backend | Done |
| [F9.3b](F9.3b-delete-the-person-s-sign-in-records-and-end-their.md) | Delete the person's sign-in records and end their sessions everywhere | Backend | Done |
| [F9.3c](F9.3c-add-a-delete-button-with-a-clear-confirmation.md) | Add a delete button with a clear confirmation | Frontend | Done |
