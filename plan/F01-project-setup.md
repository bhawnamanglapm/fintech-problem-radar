# F1 Project setup

**Goal:** Run the fintech app as its own project, separate from the travel radar  
**Priority:** Must

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## [F1.2 Replace the travel text](F01-project-setup/F1.2-replace-the-travel-text/README.md)

- **Done when:** A search for travel wording finds it only in the travel sample data, which F2.3 replaces
- **Depends on:** F1.4
- **Code:** Change. Main files: sweep.py, digest.py, emailer.py, billing.py, server.py, Landing.tsx, Live.tsx, Layout.tsx, Misc.tsx, Trends.tsx, index.html, razorpay.ts, design_guidelines.json

- [ ] **[F1.2a](F01-project-setup/F1.2-replace-the-travel-text/F1.2a-replace-travel-product-names-sender-name-reply.md)** Replace travel product names, sender name, reply address, email text and AI prompt wording in the backend (Backend)
- [ ] **[F1.2b](F01-project-setup/F1.2-replace-the-travel-text/F1.2b-replace-travel-page-titles-hero-text-faq-and-page.md)** Replace travel page titles, hero text, FAQ and page metadata with fintech wording (Frontend)
- [ ] **[F1.2c](F01-project-setup/F1.2-replace-the-travel-text/F1.2c-replace-the-travel-hero-image-favicon-and-logo.md)** Replace the travel hero image, favicon and logo (Frontend)
- [ ] **[F1.2d](F01-project-setup/F1.2-replace-the-travel-text/F1.2d-rewrite-design-guidelines-json-for-fintech-or.md)** Rewrite design_guidelines.json for fintech, or delete it: nothing in the code reads it (Content)

## [F1.3 Create the fintech environment](F01-project-setup/F1.3-create-the-fintech-environment/README.md)

- **Done when:** The fintech app runs on its own address with its own database and keys
- **Depends on:** F1.5
- **Code:** New. Main files: backend/.env

- [ ] **[F1.3a](F01-project-setup/F1.3-create-the-fintech-environment/F1.3a-create-the-fintech-deployment-and-its-own.md)** Create the fintech deployment and its own database (DB_NAME) (DevOps)
- [ ] **[F1.3b](F01-project-setup/F1.3-create-the-fintech-environment/F1.3b-set-keys-for-ai-email-sign-in-and-the-scheduled.md)** Set keys for AI, email, sign-in and the scheduled job; keep them out of the repo (DevOps)
- [ ] **[F1.3c](F01-project-setup/F1.3-create-the-fintech-environment/F1.3c-set-cors-origins-to-the-real-site-address-instead.md)** Set CORS_ORIGINS to the real site address instead of * (DevOps)
- [ ] **[F1.3d](F01-project-setup/F1.3-create-the-fintech-environment/F1.3d-connect-the-chosen-web-address.md)** Connect the chosen web address (DevOps)

## [F1.4 Run the app locally for real](F01-project-setup/F1.4-run-the-app-locally-for-real/README.md)

- **Done when:** setup.cmd finishes on Windows, sign-in works with real Clerk test keys, and one real sweep saves findings
- **Depends on:** None
- **Code:** Change. Main files: setup.cmd, backend/.env, backend/requirements.txt, backend/lib/sweep.py

- [ ] **[F1.4a](F01-project-setup/F1.4-run-the-app-locally-for-real/F1.4a-install-the-tools-and-run-setup-cmd-on-windows.md)** Install the tools and run setup.cmd on Windows; fix anything it stops on (DevOps)
- [ ] **[F1.4b](F01-project-setup/F1.4-run-the-app-locally-for-real/F1.4b-sign-in-with-clerk-test-keys-and-open-the-admin.md)** Sign in with Clerk test keys and open the admin page as ADMIN_EMAIL (QA)
- [ ] **[F1.4c](F01-project-setup/F1.4-run-the-app-locally-for-real/F1.4c-set-a-spending-limit-in-claude-console-then-run.md)** Set a spending limit in Claude Console, then run one real sweep and check the findings saved (AI)
- [ ] **[F1.4d](F01-project-setup/F1.4-run-the-app-locally-for-real/F1.4d-remove-python-packages-the-app-does-not-import.md)** Remove Python packages the app does not import from requirements.txt (Backend)

## [F1.5 Move off Emergent](F01-project-setup/F1.5-move-off-emergent/README.md)

- **Done when:** Email sends and the scheduled sweep runs with no Emergent service or key
- **Depends on:** F1.4
- **Code:** Change. Main files: backend/emailer.py, .emergent/crons.yml, backend/.env.example, README.md

- [ ] **[F1.5a](F01-project-setup/F1.5-move-off-emergent/F1.5a-choose-where-to-host-the-app-and-its-database.md)** Choose where to host the app and its database (DevOps)
- [ ] **[F1.5b](F01-project-setup/F1.5-move-off-emergent/F1.5b-choose-an-email-provider-and-switch-emailer-py-to.md)** Choose an email provider and switch emailer.py to it (Backend)
- [ ] **[F1.5c](F01-project-setup/F1.5-move-off-emergent/F1.5c-choose-a-scheduler-that-calls-api-cron-sweep-with.md)** Choose a scheduler that calls /api/cron/sweep with WEBHOOK_CRON_SECRET (DevOps)
- [ ] **[F1.5d](F01-project-setup/F1.5-move-off-emergent/F1.5d-remove-emergent-email-key-integration-proxy-url.md)** Remove EMERGENT_EMAIL_KEY, INTEGRATION_PROXY_URL and the .emergent folder; update .env.example and the README (Backend)
