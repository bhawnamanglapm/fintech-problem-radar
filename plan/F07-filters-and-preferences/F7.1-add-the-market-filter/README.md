# F7.1 Add the market filter

- **Feature:** [F7 Filters and preferences](../../F07-filters-and-preferences.md)
- **Priority:** Must
- **Done when:** Market and category work together, and the filtered page can be shared by link
- **Depends on:** [F2.2 Add the new finding fields](../../F02-finding-data-model/F2.2-add-the-new-finding-fields/README.md), [F6.2 Open the findings list](../../F06-public-pages/F6.2-open-the-findings-list/README.md)
- **Code:** Change. Main files: components/FilterBar.tsx, routers/findings.py, lib/constants.ts, components/Board.tsx, tests/test_market_filter.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F7.1a](F7.1a-accept-one-or-more-markets-and-categories-in-the.md) | Accept one or more markets and categories in the findings API | Backend | Done |
| [F7.1b](F7.1b-add-a-market-selector-to-the-filter-bar-and.md) | Add a market selector to the filter bar, and remove region and its filter | Frontend | Done |
| [F7.1c](F7.1c-keep-filters-in-the-page-address-and-add-a-clear.md) | Keep filters in the page address and add a clear-all button | Frontend | Done |
