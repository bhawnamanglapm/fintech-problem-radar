# F5.4 Add public corrections

- **Feature:** [F5 Editor review](../../F05-editor-review.md)
- **Priority:** Must
- **Done when:** A corrected finding shows what changed and when; readers can report an error
- **Depends on:** [F5.2 Build the review API](../../F05-editor-review/F5.2-build-the-review-api/README.md)
- **Code:** New. Main files: backend/routers/review.py, backend/routers/findings.py, backend/models/schemas.py, frontend/src/pages/Corrections.tsx, frontend/src/pages/FindingDetail.tsx, frontend/src/pages/Review.tsx, backend/tests/test_review.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F5.4a](F5.4a-save-a-correction-note-when-a-published-finding.md) | Save a correction note when a published finding changes | Backend | Done |
| [F5.4b](F5.4b-show-the-note-on-the-finding-and-on-a-corrections.md) | Show the note on the finding and on a corrections page | Frontend | Done |
| [F5.4c](F5.4c-add-a-report-an-error-link-to-every-finding.md) | Add a "Report an error" link to every finding | Frontend | Done |
