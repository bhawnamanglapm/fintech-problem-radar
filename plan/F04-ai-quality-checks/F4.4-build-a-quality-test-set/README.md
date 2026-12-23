# F4.4 Build a quality test set

- **Feature:** [F4 AI quality checks](../../F04-ai-quality-checks.md)
- **Priority:** Must
- **Done when:** At least 95% of 50 checked findings match their source and every link opens
- **Depends on:** [F4.2 Check claims against the source](../../F04-ai-quality-checks/F4.2-check-claims-against-the-source/README.md)
- **Code:** New. Main files: backend/quality/ (new), lib/checks.py, tests/test_quality.py, tests/test_quality_set.py, docs/quality-test-set.md

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F4.4a](F4.4a-collect-and-hand-label-50-findings-across-markets.md) | Collect and hand-label 50 findings across markets and categories (export with quality/export_set.py; label in quality/set.csv) | QA | To do |
| [F4.4b](F4.4b-write-a-script-that-scores-a-prompt-or-model.md) | Write a script that scores a prompt or model against the set | QA | Done |
| [F4.4c](F4.4c-run-it-before-every-prompt-or-model-change.md) | Run it before every prompt or model change | QA | Done |
| [F4.4d](F4.4d-compare-haiku-and-sonnet-on-the-set-and-use-the.md) | Compare Haiku and Sonnet on the set and use the cheapest model that passes | AI | To do |
