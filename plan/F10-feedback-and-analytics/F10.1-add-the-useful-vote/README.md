# F10.1 Add the useful vote

- **Feature:** [F10 Feedback and analytics](../../F10-feedback-and-analytics.md)
- **Priority:** Must
- **Done when:** A person can vote once per finding and change the vote
- **Depends on:** [F6.3 Update the finding page](../../F06-public-pages/F6.3-update-the-finding-page/README.md)
- **Code:** New. Main files: backend/lib/feedback.py, backend/routers/feedback.py, frontend/src/components/VoteBox.tsx, frontend/src/pages/Vote.tsx, backend/lib/digest.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F10.1a](F10.1a-save-one-yes-or-no-vote-per-person-per-finding.md) | Save one yes or no vote per person per finding | Backend | Done |
| [F10.1b](F10.1b-add-was-this-useful-to-the-finding-page.md) | Add "Was this useful?" to the finding page | Frontend | Done |
| [F10.1c](F10.1c-add-vote-links-to-the-email-that-ask-for.md) | Add vote links to the email that ask for confirmation, so link scanners do not vote | Backend | Done |
