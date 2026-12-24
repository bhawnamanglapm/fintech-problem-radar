# F9 Accounts and privacy

**Goal:** Collect little data, with clear consent and easy exit  
**Priority:** Must

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## [F9.1 Add email consent](F09-accounts-and-privacy/F9.1-add-email-consent/README.md)

- **Done when:** Nobody gets the daily email until they tick an unticked box
- **Depends on:** F1.3, F1.6
- **Code:** Change. Main files: backend/lib/consent.py, backend/routers/account.py, backend/models/schemas.py, frontend/src/components/EmailConsent.tsx, frontend/src/pages/Account.tsx

- [x] **[F9.1a](F09-accounts-and-privacy/F9.1-add-email-consent/F9.1a-change-email-on-to-false-by-default-it-is.md)** Change email_on to false by default; it is currently true (Backend)
- [x] **[F9.1b](F09-accounts-and-privacy/F9.1-add-email-consent/F9.1b-add-an-unticked-consent-box-to-sign-up-or-the.md)** Add an unticked consent box to sign-up or the first account screen (Frontend)
- [x] **[F9.1c](F09-accounts-and-privacy/F9.1-add-email-consent/F9.1c-save-the-time-wording-version-and-source-of.md)** Save the time, wording version and source of consent (Backend)

## [F9.2 Simplify unsubscribe](F09-accounts-and-privacy/F9.2-simplify-unsubscribe/README.md)

- **Done when:** One click stops the email without signing in
- **Depends on:** F9.1
- **Code:** Reuse. Main files: backend/lib/consent.py, backend/routers/account.py, frontend/src/pages/Misc.tsx, backend/lib/digest.py

- [x] **[F9.2a](F09-accounts-and-privacy/F9.2-simplify-unsubscribe/F9.2a-confirm-the-existing-unsubscribe-link-still-works.md)** Confirm the existing unsubscribe link still works (QA)
- [x] **[F9.2b](F09-accounts-and-privacy/F9.2-simplify-unsubscribe/F9.2b-record-the-withdrawal-of-consent.md)** Record the withdrawal of consent (Backend)
- [x] **[F9.2c](F09-accounts-and-privacy/F9.2-simplify-unsubscribe/F9.2c-add-a-link-to-change-preferences-instead.md)** Add a link to change preferences instead (Frontend)

## [F9.3 Add account deletion](F09-accounts-and-privacy/F9.3-add-account-deletion/README.md)

- **Done when:** Deleting an account removes the person's data and sign-in records
- **Depends on:** F9.1
- **Code:** New. Main files: backend/lib/account_data.py, backend/routers/account.py, frontend/src/pages/Account.tsx, backend/tests/test_privacy.py

- [x] **[F9.3a](F09-accounts-and-privacy/F9.3-add-account-deletion/F9.3a-delete-the-profile-preferences-votes-and-saved.md)** Delete the profile, preferences, votes and saved views (Backend)
- [x] **[F9.3b](F09-accounts-and-privacy/F9.3-add-account-deletion/F9.3b-delete-the-person-s-sign-in-records-and-end-their.md)** Delete the person's sign-in records and end their sessions everywhere (Backend)
- [x] **[F9.3c](F09-accounts-and-privacy/F9.3-add-account-deletion/F9.3c-add-a-delete-button-with-a-clear-confirmation.md)** Add a delete button with a clear confirmation (Frontend)

## [F9.4 Add legal pages](F09-accounts-and-privacy/F9.4-add-legal-pages/README.md)

- **Done when:** Privacy, terms and contact pages are linked in the footer and match what the app does
- **Depends on:** F9.1
- **Code:** New. Main files: frontend/src/pages/Legal.tsx, frontend/src/components/Layout.tsx, frontend/src/App.tsx

- [ ] **[F9.4a](F09-accounts-and-privacy/F9.4-add-legal-pages/F9.4a-write-privacy-terms-and-contact-pages-then-get.md)** Write privacy, terms and contact pages, then get them legally reviewed (Content)
- [x] **[F9.4b](F09-accounts-and-privacy/F9.4-add-legal-pages/F9.4b-add-the-pages-and-footer-links.md)** Add the pages and footer links (Frontend)
- [x] **[F9.4c](F09-accounts-and-privacy/F9.4-add-legal-pages/F9.4c-state-that-content-is-not-legal-or-investment.md)** State that content is not legal or investment advice (Content)
