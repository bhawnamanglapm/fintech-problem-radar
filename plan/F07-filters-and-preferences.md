# F7 Filters and preferences

**Goal:** Let people see only the markets and problems they care about  
**Priority:** Must

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## [F7.1 Add the market filter](F07-filters-and-preferences/F7.1-add-the-market-filter/README.md)

- **Done when:** Market and category work together, and the filtered page can be shared by link
- **Depends on:** F2.2, F6.2
- **Code:** Change. Main files: components/FilterBar.tsx, routers/findings.py, lib/constants.ts, components/Board.tsx, tests/test_market_filter.py

- [x] **[F7.1a](F07-filters-and-preferences/F7.1-add-the-market-filter/F7.1a-accept-one-or-more-markets-and-categories-in-the.md)** Accept one or more markets and categories in the findings API (Backend)
- [x] **[F7.1b](F07-filters-and-preferences/F7.1-add-the-market-filter/F7.1b-add-a-market-selector-to-the-filter-bar-and.md)** Add a market selector to the filter bar, and remove region and its filter (Frontend)
- [x] **[F7.1c](F07-filters-and-preferences/F7.1-add-the-market-filter/F7.1c-keep-filters-in-the-page-address-and-add-a-clear.md)** Keep filters in the page address and add a clear-all button (Frontend)

## [F7.2 Save market preferences](F07-filters-and-preferences/F7.2-save-market-preferences/README.md)

- **Done when:** A person's chosen markets and categories control their email
- **Depends on:** F7.1
- **Code:** Change. Main files: routers/account.py, models/schemas.py, pages/Account.tsx, lib/digest.py, tests/test_market_prefs.py

- [x] **[F7.2a](F07-filters-and-preferences/F7.2-save-market-preferences/F7.2a-add-markets-to-user-preferences-with-all-five.md)** Add markets to user preferences, with all five selected at first (Backend)
- [x] **[F7.2b](F07-filters-and-preferences/F7.2-save-market-preferences/F7.2b-allow-free-users-to-choose-categories-and-markets.md)** Allow free users to choose categories and markets (Backend)
- [x] **[F7.2c](F07-filters-and-preferences/F7.2-save-market-preferences/F7.2c-add-market-and-category-choices-to-the-account.md)** Add market and category choices to the account page (Frontend)
