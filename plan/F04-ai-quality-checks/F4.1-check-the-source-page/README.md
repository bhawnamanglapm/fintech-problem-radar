# F4.1 Check the source page

- **Feature:** [F4 AI quality checks](../../F04-ai-quality-checks.md)
- **Priority:** Must
- **Done when:** No finding is published with a dead link or a publication date older than 14 days
- **Depends on:** [F3.2 Sweep each category separately](../../F03-sweep-engine/F3.2-sweep-each-category-separately/README.md)
- **Code:** New. Main files: backend/lib/checks.py, sweep.py, sources.py, models/schemas.py, frontend/src/lib/types.ts, tests/test_checks.py, docs/link-permission-requests.md

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F4.1a](F4.1a-open-the-link-safely-time-limit-size-limit-and-no.md) | Open the link safely: time limit, size limit and no private network addresses | Backend | Done |
| [F4.1b](F4.1b-confirm-the-publication-date-send-items-with-no.md) | Confirm the publication date; send items with no clear date to review | Backend | Done |
| [F4.1c](F4.1c-reject-items-older-than-14-days.md) | Reject items older than 14 days | Backend | Done |
| [F4.1d](F4.1d-handle-pages-that-block-automated-access-by.md) | Handle pages that block automated access by sending the item to review; obey robots.txt and never open sites whose terms forbid bots (FCA) | Backend | Done |
