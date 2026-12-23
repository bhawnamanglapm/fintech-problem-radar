# F5.1 Show only published findings

- **Feature:** [F5 Editor review](../../F05-editor-review.md)
- **Priority:** Must
- **Done when:** A pending or withdrawn finding appears nowhere public: list, detail, counts, trends or email
- **Depends on:** [F2.2 Add the new finding fields](../../F02-finding-data-model/F2.2-add-the-new-finding-fields/README.md)
- **Code:** Change. Main files: routers/findings.py, lib/digest.py, seed.py, lib/db.py, tests/test_public_status.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F5.1a](F5.1a-add-the-published-filter-to-list-detail-recent.md) | Add the published filter to list, detail, recent, stats, filters and trends | Backend | Done |
| [F5.1b](F5.1b-select-email-findings-by-published-at-not-found.md) | Select email findings by published_at, not found_at, so items approved later are not missed | Backend | Done |
| [F5.1c](F5.1c-test-every-public-route-with-a-pending-and-a.md) | Test every public route with a pending and a withdrawn item | QA | Done |
