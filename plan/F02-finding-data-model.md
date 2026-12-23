# F2 Finding data model

**Goal:** Store everything a PM needs to trust and act on a finding  
**Priority:** Must

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## [F2.1 Switch to the fintech categories](F02-finding-data-model/F2.1-switch-to-the-fintech-categories/README.md)

- **Done when:** Only customer_pain, regulation, outage and industry are accepted and shown
- **Depends on:** F1.4
- **Code:** Change. Main files: schemas.py, digest.py, findings.py, sweep.py, seed.py, tests/test_categories.py, types.ts, constants.ts, TrendsCharts.tsx

- [x] **[F2.1a](F02-finding-data-model/F2.1-switch-to-the-fintech-categories/F2.1a-replace-the-travel-categories-in-the-fixed.md)** Replace the travel categories in the fixed Category type with the four fintech ones (Backend)
- [x] **[F2.1b](F02-finding-data-model/F2.1-switch-to-the-fintech-categories/F2.1b-change-the-daily-trends-response-from-fixed.md)** Change the daily trends response from fixed category fields to a category-to-count map (Backend)
- [x] **[F2.1c](F02-finding-data-model/F2.1-switch-to-the-fintech-categories/F2.1c-update-types-badges-and-trend-charts-for-the.md)** Update types, badges and trend charts for the fintech categories (Frontend)

## [F2.2 Add the new finding fields](F02-finding-data-model/F2.2-add-the-new-finding-fields/README.md)

- **Done when:** A finding with all fields on the Finding fields tab saves, reloads and shows in the API
- **Depends on:** F2.1
- **Code:** Change. Main files: schemas.py, findings.py, sweep.py, db.py, tests/test_finding_fields.py, types.ts

- [x] **[F2.2a](F02-finding-data-model/F2.2-add-the-new-finding-fields/F2.2a-add-market-confidence-key-date-key-date-label.md)** Add market, confidence, key_date, key_date_label, buyer and existing_solutions (Backend)
- [x] **[F2.2b](F02-finding-data-model/F2.2-add-the-new-finding-fields/F2.2b-add-status-published-at-reviewed-by-and-review.md)** Add status, published_at, reviewed_by and review_reason (Backend)
- [x] **[F2.2c](F02-finding-data-model/F2.2-add-the-new-finding-fields/F2.2c-validate-the-date-format-allowed-markets-and.md)** Validate the date format, allowed markets and allowed confidence values (Backend)
- [x] **[F2.2d](F02-finding-data-model/F2.2-add-the-new-finding-fields/F2.2d-add-indexes-for-status-market-and-published-at.md)** Add indexes for status, market and published_at (Backend)
- [x] **[F2.2e](F02-finding-data-model/F2.2-add-the-new-finding-fields/F2.2e-mirror-the-new-fields-in-types-ts.md)** Mirror the new fields in types.ts (Frontend)

## [F2.3 Create fintech sample data](F02-finding-data-model/F2.3-create-fintech-sample-data/README.md)

- **Done when:** The demo board shows 12 fintech samples, each clearly marked as sample data
- **Depends on:** F2.2
- **Code:** Change. Main files: backend/seed.py, backend/tests/test_seed.py

- [x] **[F2.3a](F02-finding-data-model/F2.3-create-fintech-sample-data/F2.3a-write-12-sample-findings-across-all-categories.md)** Write 12 sample findings across all categories and launch markets (Content)
- [x] **[F2.3b](F02-finding-data-model/F2.3-create-fintech-sample-data/F2.3b-replace-the-travel-samples-and-keep-is-demo-set.md)** Replace the travel samples and keep is_demo set to true (their categories were renamed in F2.1) (Backend)
