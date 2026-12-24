# F12.1 Write backend tests

- **Feature:** [F12 Testing and release](../../F12-testing-and-release.md)
- **Priority:** Must
- **Done when:** Tests cover the main rules and run without real AI or email calls
- **Depends on:** [F5.2 Build the review API](../../F05-editor-review/F5.2-build-the-review-api/README.md), [F8.2 Fix the sending schedule](../../F08-daily-email/F8.2-fix-the-sending-schedule/README.md), [F9.3 Add account deletion](../../F09-accounts-and-privacy/F9.3-add-account-deletion/README.md)
- **Code:** New. Main files: backend/tests/conftest.py, backend/tests/test_rules.py, backend/tests/README.md

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F12.1a](F12.1a-test-parsing-dates-duplicates-sensitive-flags-and.md) | Test parsing, dates, duplicates, sensitive flags and status changes | QA | Done |
| [F12.1b](F12.1b-test-consent-deletion-unsubscribe-and-email.md) | Test consent, deletion, unsubscribe and email selection | QA | Done |
| [F12.1c](F12.1c-use-fake-ai-email-and-sign-in-services.md) | Use fake AI, email and sign-in services | QA | Done |
