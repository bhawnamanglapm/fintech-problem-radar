# F6.2 Open the findings list

- **Feature:** [F6 Public pages](../../F06-public-pages.md)
- **Priority:** Must
- **Done when:** Anyone can browse published findings without an account or Pro plan
- **Depends on:** [F5.1 Show only published findings](../../F05-editor-review/F5.1-show-only-published-findings/README.md)
- **Code:** Change. Main files: backend/lib/members.py, backend/routers/findings.py, frontend/src/components/Board.tsx, frontend/src/pages/Live.tsx, frontend/src/lib/hooks.ts, backend/tests/test_open_board.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F6.2a](F6.2a-add-a-setting-that-turns-the-pro-gate-off.md) | Add a setting that turns the Pro gate off | Backend | Done |
| [F6.2b](F6.2b-load-results-in-pages-instead-of-up-to-300-at-once.md) | Load results in pages instead of up to 300 at once | Backend | Done |
| [F6.2c](F6.2c-remove-pro-messages-and-add-loading-empty-and.md) | Remove Pro messages and add loading, empty and error states | Frontend | Done |
