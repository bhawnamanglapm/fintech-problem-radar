# F3.1 Write the fintech search prompt

- **Feature:** [F3 Sweep engine](../../F03-sweep-engine.md)
- **Priority:** Must
- **Done when:** A test sweep returns valid items for every category without travel content
- **Depends on:** [F2.2 Add the new finding fields](../../F02-finding-data-model/F2.2-add-the-new-finding-fields/README.md)
- **Code:** Change. Main files: backend/lib/sweep.py, backend/tests/test_sweep_prompt.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F3.1a](F3.1a-add-examples-of-what-counts-and-what-does-not-to.md) | Add examples of what counts and what does not to each category (the category definitions were written in F2.1) | AI | Done |
| [F3.1b](F3.1b-ask-for-the-new-fields-and-tell-the-model-to.md) | Ask for the new fields and tell the model to leave unknown values empty, never guess | AI | Done |
| [F3.1c](F3.1c-block-investment-advice-crypto-price-news-and.md) | Block investment advice, crypto price news and company promotion (crypto outages, hacks and scams still count) | AI | Done |
| [F3.1d](F3.1d-remove-the-current-instruction-that-favours-india.md) | Remove the current instruction that favours India and South Asia | AI | Done |
| [F3.1e](F3.1e-run-one-paid-test-sweep-once-anthropic-api-key.md) | Run one paid test sweep once ANTHROPIC_API_KEY and a spending limit are set; check every category comes back with markets and nothing about travel | AI | To do |
