# F12 Testing and release

**Goal:** Release safely  
**Priority:** Must

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## [F12.1 Write backend tests](F12-testing-and-release/F12.1-write-backend-tests/README.md)

- **Done when:** Tests cover the main rules and run without real AI or email calls
- **Depends on:** F5.2, F8.2, F9.3
- **Code:** New. Main files: backend/tests/conftest.py, backend/tests/test_rules.py, backend/tests/README.md

- [x] **[F12.1a](F12-testing-and-release/F12.1-write-backend-tests/F12.1a-test-parsing-dates-duplicates-sensitive-flags-and.md)** Test parsing, dates, duplicates, sensitive flags and status changes (QA)
- [x] **[F12.1b](F12-testing-and-release/F12.1-write-backend-tests/F12.1b-test-consent-deletion-unsubscribe-and-email.md)** Test consent, deletion, unsubscribe and email selection (QA)
- [x] **[F12.1c](F12-testing-and-release/F12.1-write-backend-tests/F12.1c-use-fake-ai-email-and-sign-in-services.md)** Use fake AI, email and sign-in services (QA)

## [F12.2 Write browser tests](F12-testing-and-release/F12.2-write-browser-tests/README.md)

- **Done when:** The main visitor, subscriber and editor journeys pass
- **Depends on:** F6.3, F7.2, F9.3
- **Code:** New. Main files: tests/e2e/conftest.py, tests/e2e/test_journeys.py, tests/e2e/README.md

- [x] **[F12.2a](F12-testing-and-release/F12.2-write-browser-tests/F12.2a-visitor-homepage-filter-open-a-finding-open-its.md)** Visitor: homepage, filter, open a finding, open its source (QA)
- [x] **[F12.2b](F12-testing-and-release/F12.2-write-browser-tests/F12.2b-subscriber-sign-up-consent-set-preferences.md)** Subscriber: sign up, consent, set preferences, unsubscribe, delete account (QA)
- [x] **[F12.2c](F12-testing-and-release/F12.2-write-browser-tests/F12.2c-editor-approve-edit-and-withdraw-a-finding.md)** Editor: approve, edit and withdraw a finding (QA)

## [F12.3 Automate checks](F12-testing-and-release/F12.3-automate-checks/README.md)

- **Done when:** A change cannot be merged when a test or build fails
- **Depends on:** F12.1, F12.2
- **Code:** New. Main files: .github/workflows/ci.yml, docs/release.md

- [x] **[F12.3a](F12-testing-and-release/F12.3-automate-checks/F12.3a-run-tests-type-checks-and-builds-on-every-pull.md)** Run tests, type checks and builds on every pull request (DevOps)

## [F12.4 Release](F12-testing-and-release/F12.4-release/README.md)

- **Done when:** All release checks pass and the previous version can be restored
- **Depends on:** F1.2, F2.3, F3.3, F3.4, F4.4, F5.3, F5.4, F6.1, F6.4, F8.3, F9.2, F9.4, F10.3, F11.1, F11.2, F11.3, F12.3, F1.5, F1.6, F10.4, F12.5
- **Code:** New. Main files: tests/e2e/test_journeys.py, docs/release.md

- [ ] **[F12.4a](F12-testing-and-release/F12.4-release/F12.4a-run-three-scheduled-sweeps-in-a-row-with-no.md)** Run three scheduled sweeps in a row with no unnoticed failure (QA)
- [x] **[F12.4b](F12-testing-and-release/F12.4-release/F12.4b-confirm-a-bad-finding-can-be-withdrawn-within.md)** Confirm a bad finding can be withdrawn within five minutes (QA)
- [x] **[F12.4c](F12-testing-and-release/F12.4-release/F12.4c-write-and-test-the-steps-to-restore-the-previous.md)** Write and test the steps to restore the previous version (DevOps)
- [ ] **[F12.4d](F12-testing-and-release/F12.4-release/F12.4d-release-to-beta-users-first.md)** Release to beta users first (DevOps)
- [ ] **[F12.4e](F12-testing-and-release/F12.4-release/F12.4e-update-the-readme-s-current-state-once-f1-to-f3.md)** Update the README's current state once F1 to F3 are done (Content)

## [F12.5 Find beta readers](F12-testing-and-release/F12.5-find-beta-readers/README.md)

- **Done when:** A list of people who agreed to try the beta is ready before release
- **Depends on:** None
- **Code:** No code change

- [ ] **[F12.5a](F12-testing-and-release/F12.5-find-beta-readers/F12.5a-decide-who-the-first-readers-are-and-where-to.md)** Decide who the first readers are and where to reach them (Content)
- [ ] **[F12.5b](F12-testing-and-release/F12.5-find-beta-readers/F12.5b-invite-them-and-keep-a-list-of-who-agreed.md)** Invite them and keep a list of who agreed (Content)
