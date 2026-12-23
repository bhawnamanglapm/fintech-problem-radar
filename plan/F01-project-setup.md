# F1 Project setup

**Goal:** Run the fintech app as its own project, separate from the travel radar  
**Priority:** Must

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## [F1.2 Replace the travel text](F01-project-setup/F1.2-replace-the-travel-text/README.md)

- **Done when:** A search for travel wording finds it only in the categories (F2.1), the AI prompt (F3.1) and the sample data (F2.3)
- **Depends on:** F1.4
- **Code:** Change. Main files: digest.py, emailer.py, billing.py, server.py, index.html, Layout.tsx, Auth.tsx, Landing.tsx, Live.tsx, Trends.tsx, FindingDetail.tsx, razorpay.ts, public/ icons

- [x] **[F1.2a](F01-project-setup/F1.2-replace-the-travel-text/F1.2a-replace-travel-product-names-sender-name-reply.md)** Replace travel product names, sender name, reply address and email text in the backend (Backend)
- [x] **[F1.2b](F01-project-setup/F1.2-replace-the-travel-text/F1.2b-replace-travel-page-titles-hero-text-faq-and-page.md)** Replace travel page titles, hero text, FAQ and page metadata with fintech wording (Frontend)
- [x] **[F1.2c](F01-project-setup/F1.2-replace-the-travel-text/F1.2c-replace-the-travel-hero-image-favicon-and-logo.md)** Replace the travel hero image, favicon and logo (Frontend)
- [x] **[F1.2d](F01-project-setup/F1.2-replace-the-travel-text/F1.2d-rewrite-design-guidelines-json-for-fintech-or.md)** Rewrite design_guidelines.json for fintech, or delete it: nothing in the code reads it (Content)

## [F1.3 Create the fintech environment](F01-project-setup/F1.3-create-the-fintech-environment/README.md)

- **Done when:** The fintech app runs on its own address with its own database and keys
- **Depends on:** F1.5
- **Code:** New. Main files: render.yaml, .python-version, server.py

- [ ] **[F1.3a](F01-project-setup/F1.3-create-the-fintech-environment/F1.3a-create-the-fintech-deployment-and-its-own.md)** Create the fintech deployment and its own database (DB_NAME) (DevOps) _(In progress)_
- [ ] **[F1.3b](F01-project-setup/F1.3-create-the-fintech-environment/F1.3b-set-keys-for-ai-resend-google-sign-in-and-the.md)** Set keys for AI, Resend, Google sign-in and the scheduled job; keep them out of the repo (DevOps) _(In progress)_
- [x] **[F1.3c](F01-project-setup/F1.3-create-the-fintech-environment/F1.3c-set-cors-origins-to-the-real-site-address-instead.md)** Set CORS_ORIGINS to the real site address instead of * (DevOps)
- [ ] **[F1.3d](F01-project-setup/F1.3-create-the-fintech-environment/F1.3d-connect-the-web-address-onrender-com-for-now-a.md)** Connect the web address (onrender.com for now; a custom domain later) (DevOps) _(In progress)_

## [F1.4 Run the app locally for real](F01-project-setup/F1.4-run-the-app-locally-for-real/README.md)

- **Done when:** setup.cmd finishes on Windows, the backend starts, and one real sweep saves findings
- **Depends on:** None
- **Code:** Change. Main files: setup.cmd, backend/.env, backend/requirements.txt, backend/requirements-dev.txt, backend/lib/sweep.py

- [x] **[F1.4a](F01-project-setup/F1.4-run-the-app-locally-for-real/F1.4a-install-the-tools-and-run-setup-cmd-on-windows.md)** Install the tools and run setup.cmd on Windows; fix anything it stops on (DevOps)
- [x] **[F1.4b](F01-project-setup/F1.4-run-the-app-locally-for-real/F1.4b-start-the-backend-and-check-that-http-localhost.md)** Start the backend and check that http://localhost:8001/docs opens (QA)
- [ ] **[F1.4c](F01-project-setup/F1.4-run-the-app-locally-for-real/F1.4c-set-a-spending-limit-in-claude-console-then-run.md)** Set a spending limit in Claude Console, then run one real sweep through /api/cron/sweep and check the findings saved (AI)
- [x] **[F1.4d](F01-project-setup/F1.4-run-the-app-locally-for-real/F1.4d-remove-python-packages-the-app-does-not-import.md)** Remove Python packages the app does not import from requirements.txt (Backend)

## [F1.5 Move off Emergent](F01-project-setup/F1.5-move-off-emergent/README.md)

- **Done when:** Email sends through Resend and GitHub Actions runs the scheduled sweep, with no Emergent service or key
- **Depends on:** F1.4
- **Code:** Change. Main files: backend/emailer.py, tests/test_emailer.py, send_test_email.py, .github/workflows/scheduled-sweep.yml, routers/admin.py, vite.config.ts, package.json, backend/.env.example, README.md

- [x] **[F1.5a](F01-project-setup/F1.5-move-off-emergent/F1.5a-choose-hosting-for-an-always-on-python-backend.md)** Choose hosting for an always-on Python backend and a hosted MongoDB: Render (one web service) and a MongoDB Atlas free cluster, Singapore (DevOps)
- [x] **[F1.5b](F01-project-setup/F1.5-move-off-emergent/F1.5b-switch-emailer-py-to-resend.md)** Switch emailer.py to Resend (Backend)
- [x] **[F1.5c](F01-project-setup/F1.5-move-off-emergent/F1.5c-add-a-github-actions-schedule-that-calls-api-cron.md)** Add a GitHub Actions schedule that calls /api/cron/sweep with WEBHOOK_CRON_SECRET (DevOps)
- [x] **[F1.5d](F01-project-setup/F1.5-move-off-emergent/F1.5d-remove-emergent-email-key-integration-proxy-url.md)** Remove EMERGENT_EMAIL_KEY, INTEGRATION_PROXY_URL, the .emergent folder and Emergent's frontend dev plugins; update .env.example and the README (Backend)
- [ ] **[F1.5e](F01-project-setup/F1.5-move-off-emergent/F1.5e-verify-a-sending-domain-in-resend-once-the-app.md)** Verify a sending domain in Resend once the app has its own domain (with F1.3d), then set EMAIL_FROM to an address on it, so email reaches everyone and not only your Resend account (DevOps)

## [F1.6 Replace Clerk with the app's own sign-in](F01-project-setup/F1.6-replace-clerk-with-the-app-s-own-sign-in/README.md)

- **Done when:** People sign up and sign in with an emailed link, Google or a password, and no Clerk code, package or key is left
- **Depends on:** F1.4
- **Code:** Change. Main files: lib/auth.py, routers/auth.py, members.py, db.py, tests/test_auth.py, .env.example, App.tsx, AuthProvider.tsx, lib/auth.ts, Auth.tsx, Layout.tsx, Account.tsx, session.ts, package.json

- [x] **[F1.6a](F01-project-setup/F1.6-replace-clerk-with-the-app-s-own-sign-in/F1.6a-add-sign-in-by-emailed-link-with-an-httponly.md)** Add sign-in by emailed link with an httpOnly session cookie kept in MongoDB; locally, print the link in the terminal (Backend)
- [x] **[F1.6b](F01-project-setup/F1.6-replace-clerk-with-the-app-s-own-sign-in/F1.6b-add-continue-with-google-keep-only-the-verified.md)** Add Continue with Google; keep only the verified email address (Backend)
- [x] **[F1.6c](F01-project-setup/F1.6-replace-clerk-with-the-app-s-own-sign-in/F1.6c-add-optional-passwords-stored-only-as-a-slow-hash.md)** Add optional passwords, stored only as a slow hash (Backend)
- [x] **[F1.6d](F01-project-setup/F1.6-replace-clerk-with-the-app-s-own-sign-in/F1.6d-make-current-member-read-the-session-cookie-and.md)** Make current_member read the session cookie, and give the admin role to the verified ADMIN_EMAIL (Backend)
- [x] **[F1.6e](F01-project-setup/F1.6-replace-clerk-with-the-app-s-own-sign-in/F1.6e-limit-sign-in-attempts-and-emailed-links-per.md)** Limit sign-in attempts and emailed links per address and per network address (Backend)
- [x] **[F1.6f](F01-project-setup/F1.6-replace-clerk-with-the-app-s-own-sign-in/F1.6f-build-sign-in-and-sign-up-pages-and-replace-every.md)** Build sign-in and sign-up pages and replace every Clerk component and hook (Frontend)
- [x] **[F1.6g](F01-project-setup/F1.6-replace-clerk-with-the-app-s-own-sign-in/F1.6g-remove-clerk-auth-py-the-clerk-packages-and-keys.md)** Remove clerk_auth.py, the Clerk packages and keys; update .env.example and the README (Backend)
