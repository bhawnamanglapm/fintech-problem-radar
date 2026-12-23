# F1.6 Replace Clerk with the app's own sign-in

- **Feature:** [F1 Project setup](../../F01-project-setup.md)
- **Priority:** Must
- **Done when:** People sign up and sign in with an emailed link, Google or a password, and no Clerk code, package or key is left
- **Depends on:** [F1.4 Run the app locally for real](../../F01-project-setup/F1.4-run-the-app-locally-for-real/README.md)
- **Code:** Change. Main files: lib/auth.py, routers/auth.py, members.py, db.py, tests/test_auth.py, .env.example, App.tsx, AuthProvider.tsx, lib/auth.ts, Auth.tsx, Layout.tsx, Account.tsx, session.ts, package.json

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F1.6a](F1.6a-add-sign-in-by-emailed-link-with-an-httponly.md) | Add sign-in by emailed link with an httpOnly session cookie kept in MongoDB; locally, print the link in the terminal | Backend | Done |
| [F1.6b](F1.6b-add-continue-with-google-keep-only-the-verified.md) | Add Continue with Google; keep only the verified email address | Backend | Done |
| [F1.6c](F1.6c-add-optional-passwords-stored-only-as-a-slow-hash.md) | Add optional passwords, stored only as a slow hash | Backend | Done |
| [F1.6d](F1.6d-make-current-member-read-the-session-cookie-and.md) | Make current_member read the session cookie, and give the admin role to the verified ADMIN_EMAIL | Backend | Done |
| [F1.6e](F1.6e-limit-sign-in-attempts-and-emailed-links-per.md) | Limit sign-in attempts and emailed links per address and per network address | Backend | Done |
| [F1.6f](F1.6f-build-sign-in-and-sign-up-pages-and-replace-every.md) | Build sign-in and sign-up pages and replace every Clerk component and hook | Frontend | Done |
| [F1.6g](F1.6g-remove-clerk-auth-py-the-clerk-packages-and-keys.md) | Remove clerk_auth.py, the Clerk packages and keys; update .env.example and the README | Backend | Done |
