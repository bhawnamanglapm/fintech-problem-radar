# F10 Feedback and analytics

**Goal:** Learn whether findings are useful and people return  
**Priority:** Must

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## [F10.1 Add the useful vote](F10-feedback-and-analytics/F10.1-add-the-useful-vote/README.md)

- **Done when:** A person can vote once per finding and change the vote
- **Depends on:** F6.3
- **Code:** New. Main files: backend/lib/feedback.py, backend/routers/feedback.py, frontend/src/components/VoteBox.tsx, frontend/src/pages/Vote.tsx, backend/lib/digest.py

- [x] **[F10.1a](F10-feedback-and-analytics/F10.1-add-the-useful-vote/F10.1a-save-one-yes-or-no-vote-per-person-per-finding.md)** Save one yes or no vote per person per finding (Backend)
- [x] **[F10.1b](F10-feedback-and-analytics/F10.1-add-the-useful-vote/F10.1b-add-was-this-useful-to-the-finding-page.md)** Add "Was this useful?" to the finding page (Frontend)
- [x] **[F10.1c](F10-feedback-and-analytics/F10.1-add-the-useful-vote/F10.1c-add-vote-links-to-the-email-that-ask-for.md)** Add vote links to the email that ask for confirmation, so link scanners do not vote (Backend)

## [F10.2 Track key events](F10-feedback-and-analytics/F10.2-track-key-events/README.md)

- **Done when:** Weekly active readers can be calculated from the events
- **Depends on:** F9.1
- **Code:** New. Main files: frontend/src/lib/analytics.ts, frontend/src/components/AnalyticsConsent.tsx, backend/lib/feedback.py, backend/routers/feedback.py

- [x] **[F10.2a](F10-feedback-and-analytics/F10.2-track-key-events/F10.2a-record-page-viewed-sign-up-started-account.md)** Record: page viewed, sign-up started, account confirmed, preferences saved, finding clicked, vote, unsubscribe (Backend)
- [x] **[F10.2b](F10-feedback-and-analytics/F10.2-track-key-events/F10.2b-store-no-email-address-or-search-text-in-events.md)** Store no email address or search text in events (Backend)
- [x] **[F10.2c](F10-feedback-and-analytics/F10.2-track-key-events/F10.2c-ask-for-consent-first-where-the-law-needs-it.md)** Ask for consent first where the law needs it (Frontend)
- [x] **[F10.2d](F10-feedback-and-analytics/F10.2-track-key-events/F10.2d-do-not-use-email-tracking-pixels.md)** Do not use email tracking pixels (Backend)

## [F10.3 Build the metrics view](F10-feedback-and-analytics/F10.3-build-the-metrics-view/README.md)

- **Done when:** The admin page shows each metric with its definition
- **Depends on:** F10.1, F10.2
- **Code:** New. Main files: backend/lib/metrics.py, backend/routers/admin.py, frontend/src/pages/Admin.tsx, docs/metrics.md

- [x] **[F10.3a](F10-feedback-and-analytics/F10.3-build-the-metrics-view/F10.3a-calculate-weekly-active-readers-activation-return.md)** Calculate weekly active readers, activation, return rate, useful rate and unsubscribes (Backend)
- [x] **[F10.3b](F10-feedback-and-analytics/F10.3-build-the-metrics-view/F10.3b-show-the-figures-and-trend-on-the-admin-page.md)** Show the figures and trend on the admin page (Frontend)

## [F10.4 Set success targets](F10-feedback-and-analytics/F10.4-set-success-targets/README.md)

- **Done when:** Each metric in F10.3 has a written target, and the return rate that unlocks the paid plan is defined
- **Depends on:** None
- **Code:** No code change

- [ ] **[F10.4a](F10-feedback-and-analytics/F10.4-set-success-targets/F10.4a-write-a-target-for-each-metric-in-f10-3.md)** Write a target for each metric in F10.3 (Content)
- [ ] **[F10.4b](F10-feedback-and-analytics/F10.4-set-success-targets/F10.4b-define-the-return-rate-that-counts-as-people.md)** Define the return rate that counts as people returning regularly, for F16 (Content)
