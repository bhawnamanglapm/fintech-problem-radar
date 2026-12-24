# F6 Public pages

**Goal:** Show the value before asking anyone to sign up  
**Priority:** Must

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## [F6.1 Update the homepage](F06-public-pages/F6.1-update-the-homepage/README.md)

- **Done when:** A new visitor sees three real findings with sources and the last sweep time, with no pop-up
- **Depends on:** F5.1
- **Code:** Change. Main files: frontend/src/pages/Landing.tsx, backend/routers/findings.py, backend/models/schemas.py, backend/tests/test_public_status.py

- [x] **[F6.1a](F06-public-pages/F6.1-update-the-homepage/F6.1a-show-three-published-findings-with-market-source.md)** Show three published findings with market, source, date and product idea (Frontend)
- [x] **[F6.1b](F06-public-pages/F6.1-update-the-homepage/F6.1b-extend-the-public-recent-response-to-include.md)** Extend the public recent response to include those fields (Backend)
- [x] **[F6.1c](F06-public-pages/F6.1-update-the-homepage/F6.1c-stop-showing-sample-findings-as-recent-ones-when.md)** Stop showing sample findings as recent ones when there are no live findings; show an empty message (Backend)
- [x] **[F6.1d](F06-public-pages/F6.1-update-the-homepage/F6.1d-remove-nothing-invented-and-say-findings-are-ai.md)** Remove "nothing invented" and say findings are AI-gathered and may contain errors (Frontend)
- [x] **[F6.1e](F06-public-pages/F6.1-update-the-homepage/F6.1e-remove-pricing-sections-while-the-product-is-free.md)** Remove pricing sections while the product is free (Frontend)

## [F6.2 Open the findings list](F06-public-pages/F6.2-open-the-findings-list/README.md)

- **Done when:** Anyone can browse published findings without an account or Pro plan
- **Depends on:** F5.1
- **Code:** Change. Main files: backend/lib/members.py, backend/routers/findings.py, frontend/src/components/Board.tsx, frontend/src/pages/Live.tsx, frontend/src/lib/hooks.ts, backend/tests/test_open_board.py

- [x] **[F6.2a](F06-public-pages/F6.2-open-the-findings-list/F6.2a-add-a-setting-that-turns-the-pro-gate-off.md)** Add a setting that turns the Pro gate off (Backend)
- [x] **[F6.2b](F06-public-pages/F6.2-open-the-findings-list/F6.2b-load-results-in-pages-instead-of-up-to-300-at-once.md)** Load results in pages instead of up to 300 at once (Backend)
- [x] **[F6.2c](F06-public-pages/F6.2-open-the-findings-list/F6.2c-remove-pro-messages-and-add-loading-empty-and.md)** Remove Pro messages and add loading, empty and error states (Frontend)

## [F6.3 Update the finding page](F06-public-pages/F6.3-update-the-finding-page/README.md)

- **Done when:** Every field on the Finding fields tab marked as shown to readers is visible
- **Depends on:** F2.2, F6.2
- **Code:** Change. Main files: frontend/src/pages/FindingDetail.tsx, frontend/src/lib/constants.ts, backend/lib/share.py, backend/server.py, backend/tests/test_share.py

- [x] **[F6.3a](F06-public-pages/F6.3-update-the-finding-page/F6.3a-show-source-publisher-and-date-near-the-title.md)** Show source, publisher and date near the title (Frontend)
- [x] **[F6.3b](F06-public-pages/F6.3-update-the-finding-page/F6.3b-add-confidence-label-key-date-buyer-and-existing.md)** Add confidence label, key date, buyer and existing solutions (Frontend)
- [x] **[F6.3c](F06-public-pages/F6.3-update-the-finding-page/F6.3c-label-the-summary-and-product-idea-as-ai-generated.md)** Label the summary and product idea as AI-generated (Frontend)
- [x] **[F6.3d](F06-public-pages/F6.3-update-the-finding-page/F6.3d-add-a-page-title-and-share-preview-for-each.md)** Add a page title and share preview for each finding (Frontend)

## [F6.4 Make pages accessible](F06-public-pages/F6.4-make-pages-accessible/README.md)

- **Done when:** Main pages work at phone width, by keyboard and with a screen reader
- **Depends on:** F6.1, F6.2, F6.3
- **Code:** Change. Main files: frontend/src/index.css, components/Layout.tsx, components/FilterBar.tsx, docs/accessibility-check.md

- [x] **[F6.4a](F06-public-pages/F6.4-make-pages-accessible/F6.4a-fix-colour-contrast-focus-outlines-labels-and.md)** Fix colour contrast, focus outlines, labels and heading order (Frontend)
- [x] **[F6.4b](F06-public-pages/F6.4-make-pages-accessible/F6.4b-check-layouts-at-360-pixels-wide.md)** Check layouts at 360 pixels wide (Frontend)
- [ ] **[F6.4c](F06-public-pages/F6.4-make-pages-accessible/F6.4c-run-an-automated-accessibility-check-and-one.md)** Run an automated accessibility check and one manual screen-reader pass (QA)
