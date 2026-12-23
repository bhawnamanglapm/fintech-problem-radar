# F4.2 Check claims against the source

- **Feature:** [F4 AI quality checks](../../F04-ai-quality-checks.md)
- **Priority:** Must
- **Done when:** A made-up number or company in a test finding is caught
- **Depends on:** [F4.1 Check the source page](../../F04-ai-quality-checks/F4.1-check-the-source-page/README.md)
- **Code:** New. Main files: backend/lib/checks.py, sweep.py, models/schemas.py, tests/test_claims.py, tests/test_claims_live.py, .env.example, render.yaml

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F4.2a](F4.2a-run-a-second-ai-check-that-compares-title-summary.md) | Run a second AI check that compares title, summary, companies and dates with the page text (Claude Haiku 5.5 by default; CHECK_MODEL) | AI | Done |
| [F4.2b](F4.2b-save-the-check-result-and-the-reason.md) | Save the check result and the reason | Backend | Done |
| [F4.2c](F4.2c-send-any-unsupported-claim-to-review.md) | Send any unsupported claim to review | Backend | Done |
| [F4.2d](F4.2d-run-the-live-claim-test-once-anthropic-api-key.md) | Run the live claim test once ANTHROPIC_API_KEY and a spending limit are set: RUN_PAID_TESTS=1 pytest tests/test_claims_live.py (4 Haiku calls) must catch the made-up number and company, and flag a misconduct claim as sensitive | QA | To do |
