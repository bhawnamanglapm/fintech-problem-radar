# F8 Daily email

**Goal:** Send one short, useful email a day  
**Priority:** Must

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## [F8.1 Rewrite the email](F08-daily-email/F8.1-rewrite-the-email/README.md)

- **Done when:** The email holds 5 to 8 findings, each with a two-line problem, source and product idea
- **Depends on:** F5.1, F7.2
- **Code:** Change. Main files: backend/lib/digest.py, backend/emailer.py, tests/test_daily_email.py

- [x] **[F8.1a](F08-daily-email/F8.1-rewrite-the-email/F8.1a-pick-up-to-8-published-findings-by-severity-with.md)** Pick up to 8 published findings by severity, with a mix of markets (Backend)
- [x] **[F8.1b](F08-daily-email/F8.1-rewrite-the-email/F8.1b-never-repeat-a-finding-already-sent-to-that-person.md)** Never repeat a finding already sent to that person (Backend)
- [x] **[F8.1c](F08-daily-email/F8.1-rewrite-the-email/F8.1c-send-a-short-quiet-day-message-when-fewer-than-3.md)** Send a short quiet-day message when fewer than 3 findings pass (Backend)
- [x] **[F8.1d](F08-daily-email/F8.1-rewrite-the-email/F8.1d-add-source-links-and-links-to-the-public-finding.md)** Add source links and links to the public finding page (Backend)
- [ ] **[F8.1e](F08-daily-email/F8.1-rewrite-the-email/F8.1e-check-the-email-in-gmail-and-outlook-on-phone-and.md)** Check the email in Gmail and Outlook, on phone and desktop (QA)

## [F8.2 Fix the sending schedule](F08-daily-email/F8.2-fix-the-sending-schedule/README.md)

- **Done when:** Each subscriber gets no more than one email per day, even if the job runs twice
- **Depends on:** F8.1, F1.5
- **Code:** Change. Main files: backend/lib/digest.py, routers/admin.py, .github/workflows/scheduled-sweep.yml, .github/workflows/daily-email.yml

- [x] **[F8.2a](F08-daily-email/F8.2-fix-the-sending-schedule/F8.2a-set-one-sweep-a-day.md)** Set one sweep a day (DevOps)
- [x] **[F8.2b](F08-daily-email/F8.2-fix-the-sending-schedule/F8.2b-update-the-send-slot-logic-today-free-users-get.md)** Update the send-slot logic: today free users get email only from the first UTC slot, so a new job time could send nothing (Backend)
- [x] **[F8.2c](F08-daily-email/F8.2-fix-the-sending-schedule/F8.2c-leave-review-time-between-the-sweep-and-the-email.md)** Leave review time between the sweep and the email (Backend)

## [F8.3 Handle email failures](F08-daily-email/F8.3-handle-email-failures/README.md)

- **Done when:** A failed send is retried without sending twice
- **Depends on:** F8.2
- **Code:** Change. Main files: backend/lib/digest.py, backend/lib/email_events.py, backend/routers/account.py, backend/routers/admin.py, backend/tests/test_email_failures.py

- [x] **[F8.3a](F08-daily-email/F8.3-handle-email-failures/F8.3a-record-sent-failed-and-skipped-for-each-person.md)** Record sent, failed and skipped for each person (Backend)
- [x] **[F8.3b](F08-daily-email/F8.3-handle-email-failures/F8.3b-retry-temporary-failures-stop-sending-to.md)** Retry temporary failures; stop sending to addresses that bounce (Backend)
- [x] **[F8.3c](F08-daily-email/F8.3-handle-email-failures/F8.3c-check-that-resend-emails-carry-the-standard-one.md)** Check that Resend emails carry the standard one-click unsubscribe header (Backend)
