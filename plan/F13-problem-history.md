# F13 Problem history

**Goal:** Show when the same problem keeps appearing  
**Priority:** Later

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## [F13.1 Link related findings](F13-problem-history/F13.1-link-related-findings/README.md)

- **Done when:** A finding shows earlier related problems and the markets they affected
- **Depends on:** F12.4
- **Code:** New. Main files: backend/lib/problems.py, backend/routers/problems.py, FindingDetail.tsx, Review.tsx

- [x] **[F13.1a](F13-problem-history/F13.1-link-related-findings/F13.1a-group-findings-that-describe-the-same-underlying.md)** Group findings that describe the same underlying problem (AI)
- [x] **[F13.1b](F13-problem-history/F13.1-link-related-findings/F13.1b-let-the-editor-merge-or-split-a-group.md)** Let the editor merge or split a group (Backend)
- [x] **[F13.1c](F13-problem-history/F13.1-link-related-findings/F13.1c-show-seen-before-links-on-the-finding-page.md)** Show "Seen before" links on the finding page (Frontend)

## [F13.2 Update the trends page](F13-problem-history/F13.2-update-the-trends-page/README.md)

- **Done when:** Trends show repeated problems by market, not only counts
- **Depends on:** F13.1
- **Code:** Change. Main files: Trends.tsx, findings.py, backend/lib/problems.py

- [x] **[F13.2a](F13-problem-history/F13.2-update-the-trends-page/F13.2a-count-problem-groups-by-market-and-category.md)** Count problem groups by market and category (Backend)
- [x] **[F13.2b](F13-problem-history/F13.2-update-the-trends-page/F13.2b-add-a-repeated-problems-view.md)** Add a repeated-problems view (Frontend)
