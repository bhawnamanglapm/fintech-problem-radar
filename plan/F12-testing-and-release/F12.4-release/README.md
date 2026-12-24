# F12.4 Release

- **Feature:** [F12 Testing and release](../../F12-testing-and-release.md)
- **Priority:** Must
- **Done when:** All release checks pass and the previous version can be restored
- **Depends on:** [F1.2 Replace the travel text](../../F01-project-setup/F1.2-replace-the-travel-text/README.md), [F2.3 Create fintech sample data](../../F02-finding-data-model/F2.3-create-fintech-sample-data/README.md), [F3.3 Add the source list](../../F03-sweep-engine/F3.3-add-the-source-list/README.md), [F3.4 Improve duplicate removal](../../F03-sweep-engine/F3.4-improve-duplicate-removal/README.md), [F4.4 Build a quality test set](../../F04-ai-quality-checks/F4.4-build-a-quality-test-set/README.md), [F5.3 Build the review screen](../../F05-editor-review/F5.3-build-the-review-screen/README.md), [F5.4 Add public corrections](../../F05-editor-review/F5.4-add-public-corrections/README.md), [F6.1 Update the homepage](../../F06-public-pages/F6.1-update-the-homepage/README.md), [F6.4 Make pages accessible](../../F06-public-pages/F6.4-make-pages-accessible/README.md), [F8.3 Handle email failures](../../F08-daily-email/F8.3-handle-email-failures/README.md), [F9.2 Simplify unsubscribe](../../F09-accounts-and-privacy/F9.2-simplify-unsubscribe/README.md), [F9.4 Add legal pages](../../F09-accounts-and-privacy/F9.4-add-legal-pages/README.md), [F10.3 Build the metrics view](../../F10-feedback-and-analytics/F10.3-build-the-metrics-view/README.md), [F11.1 Add failure alerts](../../F11-monitoring-and-security/F11.1-add-failure-alerts/README.md), [F11.2 Track cost](../../F11-monitoring-and-security/F11.2-track-cost/README.md), [F11.3 Protect public endpoints](../../F11-monitoring-and-security/F11.3-protect-public-endpoints/README.md), [F12.3 Automate checks](../../F12-testing-and-release/F12.3-automate-checks/README.md), [F1.5 Move off Emergent](../../F01-project-setup/F1.5-move-off-emergent/README.md), [F1.6 Replace Clerk with the app's own sign-in](../../F01-project-setup/F1.6-replace-clerk-with-the-app-s-own-sign-in/README.md), [F10.4 Set success targets](../../F10-feedback-and-analytics/F10.4-set-success-targets/README.md), [F12.5 Find beta readers](../../F12-testing-and-release/F12.5-find-beta-readers/README.md)
- **Code:** New. Main files: tests/e2e/test_journeys.py, docs/release.md

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F12.4a](F12.4a-run-three-scheduled-sweeps-in-a-row-with-no.md) | Run three scheduled sweeps in a row with no unnoticed failure | QA | To do |
| [F12.4b](F12.4b-confirm-a-bad-finding-can-be-withdrawn-within.md) | Confirm a bad finding can be withdrawn within five minutes | QA | Done |
| [F12.4c](F12.4c-write-and-test-the-steps-to-restore-the-previous.md) | Write and test the steps to restore the previous version | DevOps | To do |
| [F12.4d](F12.4d-release-to-beta-users-first.md) | Release to beta users first | DevOps | To do |
| [F12.4e](F12.4e-update-the-readme-s-current-state-once-f1-to-f3.md) | Update the README's current state once F1 to F3 are done | Content | To do |
