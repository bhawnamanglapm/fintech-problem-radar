# F3 Sweep engine

**Goal:** Find recent, sourced fintech problems in five markets  
**Priority:** Must

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## [F3.1 Write the fintech search prompt](F03-sweep-engine/F3.1-write-the-fintech-search-prompt/README.md)

- **Done when:** A test sweep returns valid items for every category without travel content
- **Depends on:** F2.2
- **Code:** Change. Main files: backend/lib/sweep.py, backend/tests/test_sweep_prompt.py

- [x] **[F3.1a](F03-sweep-engine/F3.1-write-the-fintech-search-prompt/F3.1a-add-examples-of-what-counts-and-what-does-not-to.md)** Add examples of what counts and what does not to each category (the category definitions were written in F2.1) (AI)
- [x] **[F3.1b](F03-sweep-engine/F3.1-write-the-fintech-search-prompt/F3.1b-ask-for-the-new-fields-and-tell-the-model-to.md)** Ask for the new fields and tell the model to leave unknown values empty, never guess (AI)
- [x] **[F3.1c](F03-sweep-engine/F3.1-write-the-fintech-search-prompt/F3.1c-block-investment-advice-crypto-price-news-and.md)** Block investment advice, crypto price news and company promotion (crypto outages, hacks and scams still count) (AI)
- [x] **[F3.1d](F03-sweep-engine/F3.1-write-the-fintech-search-prompt/F3.1d-remove-the-current-instruction-that-favours-india.md)** Remove the current instruction that favours India and South Asia (AI)
- [ ] **[F3.1e](F03-sweep-engine/F3.1-write-the-fintech-search-prompt/F3.1e-run-one-paid-test-sweep-once-anthropic-api-key.md)** Run one paid test sweep once ANTHROPIC_API_KEY and a spending limit are set; check every category comes back with markets and nothing about travel (AI)

## [F3.2 Sweep each category separately](F03-sweep-engine/F3.2-sweep-each-category-separately/README.md)

- **Done when:** One run makes one search call per category, covering India, US, UK, EU and Singapore; if one category fails, the others still save
- **Depends on:** F3.1
- **Code:** New. Main files: backend/lib/sweep.py, schemas.py, tests/test_sweep_categories.py, .env.example, render.yaml, types.ts

- [x] **[F3.2a](F03-sweep-engine/F3.2-sweep-each-category-separately/F3.2a-run-one-search-call-per-category-asking-for-items.md)** Run one search call per category, asking for items from each of the five markets (Backend)
- [x] **[F3.2b](F03-sweep-engine/F3.2-sweep-each-category-separately/F3.2b-save-found-added-and-error-counts-for-each.md)** Save found, added and error counts for each category and market in the sweep record (Backend)
- [x] **[F3.2c](F03-sweep-engine/F3.2-sweep-each-category-separately/F3.2c-retry-a-failed-category-once-then-mark-it-failed.md)** Retry a failed category once, then mark it failed and keep showing its last good results (Backend)
- [x] **[F3.2d](F03-sweep-engine/F3.2-sweep-each-category-separately/F3.2d-move-the-model-name-search-limit-and-item-limit.md)** Move the model name, search limit and item limit into settings (Backend)

## [F3.3 Add the source list](F03-sweep-engine/F3.3-add-the-source-list/README.md)

- **Done when:** Regulation findings link to an official regulator address on the list
- **Depends on:** F3.2
- **Code:** New. Main files: backend/lib/sources.py, sweep.py, docs/official-sources.md, docs/link-permission-requests.md, tests/test_sources.py

- [x] **[F3.3a](F03-sweep-engine/F3.3-add-the-source-list/F3.3a-list-official-sources-rbi-sebi-npci-federal.md)** List official sources: RBI, SEBI, NPCI, Federal Reserve, OCC, CFPB, FCA, PSR, Bank of England, EBA, ECB, MAS, plus European Commission, ESMA and FATF (Content)
- [x] **[F3.3b](F03-sweep-engine/F3.3-add-the-source-list/F3.3b-check-each-site-s-terms-and-how-it-can-be-accessed.md)** Check each site's terms and how it can be accessed (Content)
- [x] **[F3.3c](F03-sweep-engine/F3.3-add-the-source-list/F3.3c-give-each-category-search-the-official-sources.md)** Give each category search the official sources for every market (Backend)
- [x] **[F3.3d](F03-sweep-engine/F3.3-add-the-source-list/F3.3d-reject-regulation-items-whose-link-is-not-on-the.md)** Reject regulation items whose link is not on the official list (Backend)
- [ ] **[F3.3e](F03-sweep-engine/F3.3-add-the-source-list/F3.3e-send-the-link-permission-requests-to-rbi-and-mas.md)** Send the link-permission requests to RBI and MAS, the notice to SEBI and the automated-check consent request to the FCA (drafts in docs/link-permission-requests.md); when RBI or MAS agree, set its linking to allowed in sources.py, and when the FCA agrees, set its automated to allowed. Also read NPCI's and FATF's terms in a browser (Content)

## [F3.4 Improve duplicate removal](F03-sweep-engine/F3.4-improve-duplicate-removal/README.md)

- **Done when:** The same story from two publishers creates one finding, not two
- **Depends on:** F3.2
- **Code:** Change. Main files: backend/lib/dedupe.py, sweep.py, db.py, models/schemas.py, frontend/src/lib/types.ts, tests/test_dedupe.py

- [x] **[F3.4a](F03-sweep-engine/F3.4-improve-duplicate-removal/F3.4a-clean-links-before-comparing-them-remove-tracking.md)** Clean links before comparing them: remove tracking codes and trailing slashes (Backend)
- [x] **[F3.4b](F03-sweep-engine/F3.4-improve-duplicate-removal/F3.4b-compare-new-items-with-recent-findings-by-meaning.md)** Compare new items with recent findings by meaning, not only by title (a free check in code: shared company plus shared words, within 14 days) (AI)
- [x] **[F3.4c](F03-sweep-engine/F3.4-improve-duplicate-removal/F3.4c-keep-extra-publishers-as-additional-sources-on.md)** Keep extra publishers as additional sources on the first finding (Backend)
