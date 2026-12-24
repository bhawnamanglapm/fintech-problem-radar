# F6.1 Update the homepage

- **Feature:** [F6 Public pages](../../F06-public-pages.md)
- **Priority:** Must
- **Done when:** A new visitor sees three real findings with sources and the last sweep time, with no pop-up
- **Depends on:** [F5.1 Show only published findings](../../F05-editor-review/F5.1-show-only-published-findings/README.md)
- **Code:** Change. Main files: frontend/src/pages/Landing.tsx, backend/routers/findings.py, backend/models/schemas.py, backend/tests/test_public_status.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F6.1a](F6.1a-show-three-published-findings-with-market-source.md) | Show three published findings with market, source, date and product idea | Frontend | Done |
| [F6.1b](F6.1b-extend-the-public-recent-response-to-include.md) | Extend the public recent response to include those fields | Backend | Done |
| [F6.1c](F6.1c-stop-showing-sample-findings-as-recent-ones-when.md) | Stop showing sample findings as recent ones when there are no live findings; show an empty message | Backend | Done |
| [F6.1d](F6.1d-remove-nothing-invented-and-say-findings-are-ai.md) | Remove "nothing invented" and say findings are AI-gathered and may contain errors | Frontend | Done |
| [F6.1e](F6.1e-remove-pricing-sections-while-the-product-is-free.md) | Remove pricing sections while the product is free | Frontend | Done |
