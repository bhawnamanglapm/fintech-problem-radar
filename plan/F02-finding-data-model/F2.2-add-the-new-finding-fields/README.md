# F2.2 Add the new finding fields

- **Feature:** [F2 Finding data model](../../F02-finding-data-model.md)
- **Priority:** Must
- **Done when:** A finding with all fields on the Finding fields tab saves, reloads and shows in the API
- **Depends on:** [F2.1 Switch to the fintech categories](../../F02-finding-data-model/F2.1-switch-to-the-fintech-categories/README.md)
- **Code:** Change. Main files: schemas.py, findings.py, sweep.py, db.py, tests/test_finding_fields.py, types.ts

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F2.2a](F2.2a-add-market-confidence-key-date-key-date-label.md) | Add market, confidence, key_date, key_date_label, buyer and existing_solutions | Backend | Done |
| [F2.2b](F2.2b-add-status-published-at-reviewed-by-and-review.md) | Add status, published_at, reviewed_by and review_reason | Backend | Done |
| [F2.2c](F2.2c-validate-the-date-format-allowed-markets-and.md) | Validate the date format, allowed markets and allowed confidence values | Backend | Done |
| [F2.2d](F2.2d-add-indexes-for-status-market-and-published-at.md) | Add indexes for status, market and published_at | Backend | Done |
| [F2.2e](F2.2e-mirror-the-new-fields-in-types-ts.md) | Mirror the new fields in types.ts | Frontend | Done |
