# F5 Editor review

**Goal:** Let the editor approve, edit or withdraw any finding  
**Priority:** Must

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## [F5.1 Show only published findings](F05-editor-review/F5.1-show-only-published-findings/README.md)

- **Done when:** A pending or withdrawn finding appears nowhere public: list, detail, counts, trends or email
- **Depends on:** F2.2
- **Code:** Change. Main files: routers/findings.py, lib/digest.py, seed.py, lib/db.py, tests/test_public_status.py

- [x] **[F5.1a](F05-editor-review/F5.1-show-only-published-findings/F5.1a-add-the-published-filter-to-list-detail-recent.md)** Add the published filter to list, detail, recent, stats, filters and trends (Backend)
- [x] **[F5.1b](F05-editor-review/F5.1-show-only-published-findings/F5.1b-select-email-findings-by-published-at-not-found.md)** Select email findings by published_at, not found_at, so items approved later are not missed (Backend)
- [x] **[F5.1c](F05-editor-review/F5.1-show-only-published-findings/F5.1c-test-every-public-route-with-a-pending-and-a.md)** Test every public route with a pending and a withdrawn item (QA)

## [F5.2 Build the review API](F05-editor-review/F5.2-build-the-review-api/README.md)

- **Done when:** Only an admin can change a status, and each change is recorded
- **Depends on:** F5.1, F4.3, F1.6
- **Code:** New. Main files: backend/routers/review.py, models/schemas.py, lib/db.py, tests/test_review.py

- [x] **[F5.2a](F05-editor-review/F5.2-build-the-review-api/F5.2a-list-pending-items-with-the-source-check-result.md)** List pending items with the source, check result and reason (Backend)
- [x] **[F5.2b](F05-editor-review/F5.2-build-the-review-api/F5.2b-add-approve-edit-reject-and-withdraw-actions.md)** Add approve, edit, reject and withdraw actions (Backend)
- [x] **[F5.2c](F05-editor-review/F5.2-build-the-review-api/F5.2c-save-who-changed-what-when-and-why.md)** Save who changed what, when and why (Backend)

## [F5.3 Build the review screen](F05-editor-review/F5.3-build-the-review-screen/README.md)

- **Done when:** The editor can clear a pending item without leaving the page, on a laptop or phone
- **Depends on:** F5.2
- **Code:** New. Main files: frontend/src/pages/Review.tsx, components/Layout.tsx, lib/hooks.ts, lib/types.ts, App.tsx, pages/Admin.tsx

- [x] **[F5.3a](F05-editor-review/F5.3-build-the-review-screen/F5.3a-show-the-finding-beside-its-source-link-and-check.md)** Show the finding beside its source link and check results (Frontend)
- [x] **[F5.3b](F05-editor-review/F5.3-build-the-review-screen/F5.3b-add-edit-fields-and-approve-reject-and-withdraw.md)** Add edit fields and approve, reject and withdraw buttons (Frontend)
- [x] **[F5.3c](F05-editor-review/F5.3-build-the-review-screen/F5.3c-ask-for-a-reason-on-reject-and-withdraw.md)** Ask for a reason on reject and withdraw (Frontend)
- [x] **[F5.3d](F05-editor-review/F5.3-build-the-review-screen/F5.3d-show-the-number-waiting-in-the-admin-menu.md)** Show the number waiting in the admin menu (Frontend)

## [F5.4 Add public corrections](F05-editor-review/F5.4-add-public-corrections/README.md)

- **Done when:** A corrected finding shows what changed and when; readers can report an error
- **Depends on:** F5.2
- **Code:** New. Main files: backend/routers/review.py, backend/routers/findings.py, backend/models/schemas.py, frontend/src/pages/Corrections.tsx, frontend/src/pages/FindingDetail.tsx, frontend/src/pages/Review.tsx, backend/tests/test_review.py

- [x] **[F5.4a](F05-editor-review/F5.4-add-public-corrections/F5.4a-save-a-correction-note-when-a-published-finding.md)** Save a correction note when a published finding changes (Backend)
- [x] **[F5.4b](F05-editor-review/F5.4-add-public-corrections/F5.4b-show-the-note-on-the-finding-and-on-a-corrections.md)** Show the note on the finding and on a corrections page (Frontend)
- [x] **[F5.4c](F05-editor-review/F5.4-add-public-corrections/F5.4c-add-a-report-an-error-link-to-every-finding.md)** Add a "Report an error" link to every finding (Frontend)
