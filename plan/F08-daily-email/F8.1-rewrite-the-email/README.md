# F8.1 Rewrite the email

- **Feature:** [F8 Daily email](../../F08-daily-email.md)
- **Priority:** Must
- **Done when:** The email holds 5 to 8 findings, each with a two-line problem, source and product idea
- **Depends on:** [F5.1 Show only published findings](../../F05-editor-review/F5.1-show-only-published-findings/README.md), [F7.2 Save market preferences](../../F07-filters-and-preferences/F7.2-save-market-preferences/README.md)
- **Code:** Change. Main files: backend/lib/digest.py, backend/emailer.py, tests/test_daily_email.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F8.1a](F8.1a-pick-up-to-8-published-findings-by-severity-with.md) | Pick up to 8 published findings by severity, with a mix of markets | Backend | Done |
| [F8.1b](F8.1b-never-repeat-a-finding-already-sent-to-that-person.md) | Never repeat a finding already sent to that person | Backend | Done |
| [F8.1c](F8.1c-send-a-short-quiet-day-message-when-fewer-than-3.md) | Send a short quiet-day message when fewer than 3 findings pass | Backend | Done |
| [F8.1d](F8.1d-add-source-links-and-links-to-the-public-finding.md) | Add source links and links to the public finding page | Backend | Done |
| [F8.1e](F8.1e-check-the-email-in-gmail-and-outlook-on-phone-and.md) | Check the email in Gmail and Outlook, on phone and desktop | QA | To do |
