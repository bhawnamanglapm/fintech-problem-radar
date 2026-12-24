# F9.1 Add email consent

- **Feature:** [F9 Accounts and privacy](../../F09-accounts-and-privacy.md)
- **Priority:** Must
- **Done when:** Nobody gets the daily email until they tick an unticked box
- **Depends on:** [F1.3 Create the fintech environment](../../F01-project-setup/F1.3-create-the-fintech-environment/README.md), [F1.6 Replace Clerk with the app's own sign-in](../../F01-project-setup/F1.6-replace-clerk-with-the-app-s-own-sign-in/README.md)
- **Code:** Change. Main files: backend/lib/consent.py, backend/routers/account.py, backend/models/schemas.py, frontend/src/components/EmailConsent.tsx, frontend/src/pages/Account.tsx

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F9.1a](F9.1a-change-email-on-to-false-by-default-it-is.md) | Change email_on to false by default; it is currently true | Backend | Done |
| [F9.1b](F9.1b-add-an-unticked-consent-box-to-sign-up-or-the.md) | Add an unticked consent box to sign-up or the first account screen | Frontend | Done |
| [F9.1c](F9.1c-save-the-time-wording-version-and-source-of.md) | Save the time, wording version and source of consent | Backend | Done |
