# F8.3 Handle email failures

- **Feature:** [F8 Daily email](../../F08-daily-email.md)
- **Priority:** Must
- **Done when:** A failed send is retried without sending twice
- **Depends on:** [F8.2 Fix the sending schedule](../../F08-daily-email/F8.2-fix-the-sending-schedule/README.md)
- **Code:** Change. Main files: backend/lib/digest.py, backend/lib/email_events.py, backend/routers/account.py, backend/routers/admin.py, backend/tests/test_email_failures.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F8.3a](F8.3a-record-sent-failed-and-skipped-for-each-person.md) | Record sent, failed and skipped for each person | Backend | Done |
| [F8.3b](F8.3b-retry-temporary-failures-stop-sending-to.md) | Retry temporary failures; stop sending to addresses that bounce | Backend | Done |
| [F8.3c](F8.3c-check-that-resend-emails-carry-the-standard-one.md) | Check that Resend emails carry the standard one-click unsubscribe header | Backend | Done |
