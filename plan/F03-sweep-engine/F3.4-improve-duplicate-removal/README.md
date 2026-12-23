# F3.4 Improve duplicate removal

- **Feature:** [F3 Sweep engine](../../F03-sweep-engine.md)
- **Priority:** Must
- **Done when:** The same story from two publishers creates one finding, not two
- **Depends on:** [F3.2 Sweep each category separately](../../F03-sweep-engine/F3.2-sweep-each-category-separately/README.md)
- **Code:** Change. Main files: backend/lib/dedupe.py, sweep.py, db.py, models/schemas.py, frontend/src/lib/types.ts, tests/test_dedupe.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F3.4a](F3.4a-clean-links-before-comparing-them-remove-tracking.md) | Clean links before comparing them: remove tracking codes and trailing slashes | Backend | Done |
| [F3.4b](F3.4b-compare-new-items-with-recent-findings-by-meaning.md) | Compare new items with recent findings by meaning, not only by title (a free check in code: shared company plus shared words, within 14 days) | AI | Done |
| [F3.4c](F3.4c-keep-extra-publishers-as-additional-sources-on.md) | Keep extra publishers as additional sources on the first finding | Backend | Done |
