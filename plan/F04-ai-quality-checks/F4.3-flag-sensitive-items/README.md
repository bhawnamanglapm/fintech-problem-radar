# F4.3 Flag sensitive items

- **Feature:** [F4 AI quality checks](../../F04-ai-quality-checks.md)
- **Priority:** Must
- **Done when:** Fraud, breach, insolvency and misconduct claims about a named company never publish automatically
- **Depends on:** [F4.2 Check claims against the source](../../F04-ai-quality-checks/F4.2-check-claims-against-the-source/README.md)
- **Code:** New. Main files: backend/lib/checks.py, sweep.py, models/schemas.py, frontend/src/lib/types.ts, tests/test_publish.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F4.3a](F4.3a-detect-the-four-sensitive-claim-types-the-claim.md) | Detect the four sensitive claim types (the claim-check AI plus a word list in code) | AI | Done |
| [F4.3b](F4.3b-set-flagged-items-to-pending-publish-only-items.md) | Set flagged items to pending; publish only items that pass every check, including that required fields such as market, confidence and buyer are filled | Backend | Done |
| [F4.3c](F4.3c-if-a-check-fails-to-run-keep-the-item-pending.md) | If a check fails to run, keep the item pending | Backend | Done |
