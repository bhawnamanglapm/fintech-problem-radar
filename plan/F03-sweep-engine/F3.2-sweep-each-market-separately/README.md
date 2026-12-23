# F3.2 Sweep each market separately

- **Feature:** [F3 Sweep engine](../../F03-sweep-engine.md)
- **Priority:** Must
- **Done when:** One run covers India, US, UK, EU and Singapore; if one market fails, the others still save
- **Depends on:** [F3.1 Write the fintech search prompt](../../F03-sweep-engine/F3.1-write-the-fintech-search-prompt/README.md)
- **Code:** New. Main files: backend/lib/sweep.py, schemas.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F3.2a](F3.2a-run-one-search-per-market-with-its-own-item-limit.md) | Run one search per market with its own item limit | Backend | To do |
| [F3.2b](F3.2b-save-found-added-and-error-counts-for-each-market.md) | Save found, added and error counts for each market in the sweep record | Backend | To do |
| [F3.2c](F3.2c-retry-a-failed-market-once-then-mark-it-failed.md) | Retry a failed market once, then mark it failed | Backend | To do |
| [F3.2d](F3.2d-move-the-model-name-search-limit-and-item-limit.md) | Move the model name, search limit and item limit into settings | Backend | To do |
