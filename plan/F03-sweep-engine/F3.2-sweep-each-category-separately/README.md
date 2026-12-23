# F3.2 Sweep each category separately

- **Feature:** [F3 Sweep engine](../../F03-sweep-engine.md)
- **Priority:** Must
- **Done when:** One run makes one search call per category, covering India, US, UK, EU and Singapore; if one category fails, the others still save
- **Depends on:** [F3.1 Write the fintech search prompt](../../F03-sweep-engine/F3.1-write-the-fintech-search-prompt/README.md)
- **Code:** New. Main files: backend/lib/sweep.py, schemas.py, tests/test_sweep_categories.py, .env.example, render.yaml, types.ts

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F3.2a](F3.2a-run-one-search-call-per-category-asking-for-items.md) | Run one search call per category, asking for items from each of the five markets | Backend | Done |
| [F3.2b](F3.2b-save-found-added-and-error-counts-for-each.md) | Save found, added and error counts for each category and market in the sweep record | Backend | Done |
| [F3.2c](F3.2c-retry-a-failed-category-once-then-mark-it-failed.md) | Retry a failed category once, then mark it failed and keep showing its last good results | Backend | Done |
| [F3.2d](F3.2d-move-the-model-name-search-limit-and-item-limit.md) | Move the model name, search limit and item limit into settings | Backend | Done |
