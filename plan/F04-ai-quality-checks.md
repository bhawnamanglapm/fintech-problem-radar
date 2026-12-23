# F4 AI quality checks

**Goal:** Stop weak, old or unsupported findings before anyone sees them  
**Priority:** Must

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## [F4.1 Check the source page](F04-ai-quality-checks/F4.1-check-the-source-page/README.md)

- **Done when:** No finding is published with a dead link or a publication date older than 14 days
- **Depends on:** F3.2
- **Code:** New. Main files: backend/lib/checks.py, sweep.py, sources.py, models/schemas.py, frontend/src/lib/types.ts, tests/test_checks.py, docs/link-permission-requests.md

- [x] **[F4.1a](F04-ai-quality-checks/F4.1-check-the-source-page/F4.1a-open-the-link-safely-time-limit-size-limit-and-no.md)** Open the link safely: time limit, size limit and no private network addresses (Backend)
- [x] **[F4.1b](F04-ai-quality-checks/F4.1-check-the-source-page/F4.1b-confirm-the-publication-date-send-items-with-no.md)** Confirm the publication date; send items with no clear date to review (Backend)
- [x] **[F4.1c](F04-ai-quality-checks/F4.1-check-the-source-page/F4.1c-reject-items-older-than-14-days.md)** Reject items older than 14 days (Backend)
- [x] **[F4.1d](F04-ai-quality-checks/F4.1-check-the-source-page/F4.1d-handle-pages-that-block-automated-access-by.md)** Handle pages that block automated access by sending the item to review; obey robots.txt and never open sites whose terms forbid bots (FCA) (Backend)

## [F4.2 Check claims against the source](F04-ai-quality-checks/F4.2-check-claims-against-the-source/README.md)

- **Done when:** A made-up number or company in a test finding is caught
- **Depends on:** F4.1
- **Code:** New. Main files: backend/lib/checks.py, sweep.py, models/schemas.py, tests/test_claims.py, tests/test_claims_live.py, .env.example, render.yaml

- [x] **[F4.2a](F04-ai-quality-checks/F4.2-check-claims-against-the-source/F4.2a-run-a-second-ai-check-that-compares-title-summary.md)** Run a second AI check that compares title, summary, companies and dates with the page text (Claude Haiku 5.5 by default; CHECK_MODEL) (AI)
- [x] **[F4.2b](F04-ai-quality-checks/F4.2-check-claims-against-the-source/F4.2b-save-the-check-result-and-the-reason.md)** Save the check result and the reason (Backend)
- [x] **[F4.2c](F04-ai-quality-checks/F4.2-check-claims-against-the-source/F4.2c-send-any-unsupported-claim-to-review.md)** Send any unsupported claim to review (Backend)
- [ ] **[F4.2d](F04-ai-quality-checks/F4.2-check-claims-against-the-source/F4.2d-run-the-live-claim-test-once-anthropic-api-key.md)** Run the live claim test once ANTHROPIC_API_KEY and a spending limit are set: RUN_PAID_TESTS=1 pytest tests/test_claims_live.py (4 Haiku calls) must catch the made-up number and company, and flag a misconduct claim as sensitive (QA)

## [F4.3 Flag sensitive items](F04-ai-quality-checks/F4.3-flag-sensitive-items/README.md)

- **Done when:** Fraud, breach, insolvency and misconduct claims about a named company never publish automatically
- **Depends on:** F4.2
- **Code:** New. Main files: backend/lib/checks.py, sweep.py, models/schemas.py, frontend/src/lib/types.ts, tests/test_publish.py

- [x] **[F4.3a](F04-ai-quality-checks/F4.3-flag-sensitive-items/F4.3a-detect-the-four-sensitive-claim-types-the-claim.md)** Detect the four sensitive claim types (the claim-check AI plus a word list in code) (AI)
- [x] **[F4.3b](F04-ai-quality-checks/F4.3-flag-sensitive-items/F4.3b-set-flagged-items-to-pending-publish-only-items.md)** Set flagged items to pending; publish only items that pass every check, including that required fields such as market, confidence and buyer are filled (Backend)
- [x] **[F4.3c](F04-ai-quality-checks/F4.3-flag-sensitive-items/F4.3c-if-a-check-fails-to-run-keep-the-item-pending.md)** If a check fails to run, keep the item pending (Backend)

## [F4.4 Build a quality test set](F04-ai-quality-checks/F4.4-build-a-quality-test-set/README.md)

- **Done when:** At least 95% of 50 checked findings match their source and every link opens
- **Depends on:** F4.2
- **Code:** New. Main files: backend/quality/ (new), lib/checks.py, tests/test_quality.py, tests/test_quality_set.py, docs/quality-test-set.md

- [ ] **[F4.4a](F04-ai-quality-checks/F4.4-build-a-quality-test-set/F4.4a-collect-and-hand-label-50-findings-across-markets.md)** Collect and hand-label 50 findings across markets and categories (export with quality/export_set.py; label in quality/set.csv) (QA)
- [x] **[F4.4b](F04-ai-quality-checks/F4.4-build-a-quality-test-set/F4.4b-write-a-script-that-scores-a-prompt-or-model.md)** Write a script that scores a prompt or model against the set (QA)
- [x] **[F4.4c](F04-ai-quality-checks/F4.4-build-a-quality-test-set/F4.4c-run-it-before-every-prompt-or-model-change.md)** Run it before every prompt or model change (QA)
- [ ] **[F4.4d](F04-ai-quality-checks/F4.4-build-a-quality-test-set/F4.4d-compare-haiku-and-sonnet-on-the-set-and-use-the.md)** Compare Haiku and Sonnet on the set and use the cheapest model that passes (AI)
