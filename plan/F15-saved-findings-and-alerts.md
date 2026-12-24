# F15 Saved findings and alerts

**Goal:** Give returning readers more control  
**Priority:** Later

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## [F15.1 Save findings](F15-saved-findings-and-alerts/F15.1-save-findings/README.md)

- **Done when:** A signed-in person can save, list and remove findings
- **Depends on:** F12.4
- **Code:** New. Main files: account.py, FindingDetail.tsx, Saved.tsx, SaveFindingButton.tsx

- [x] **[F15.1a](F15-saved-findings-and-alerts/F15.1-save-findings/F15.1a-add-save-list-and-remove-actions.md)** Add save, list and remove actions (Backend)
- [x] **[F15.1b](F15-saved-findings-and-alerts/F15.1-save-findings/F15.1b-add-a-save-button-and-saved-list.md)** Add a save button and saved list (Frontend)

## [F15.2 Add topic alerts](F15-saved-findings-and-alerts/F15.2-add-topic-alerts/README.md)

- **Done when:** A person gets an alert only for a matching, published finding
- **Depends on:** F15.1
- **Code:** Change. Main files: SavedViews.tsx, digest.py, account.py

- [x] **[F15.2a](F15-saved-findings-and-alerts/F15.2-add-topic-alerts/F15.2a-turn-existing-saved-views-into-alerts.md)** Turn existing saved views into alerts (Backend)
- [x] **[F15.2b](F15-saved-findings-and-alerts/F15.2-add-topic-alerts/F15.2b-group-alerts-so-nobody-receives-a-flood-of-email.md)** Group alerts so nobody receives a flood of email (Backend)
- [x] **[F15.2c](F15-saved-findings-and-alerts/F15.2-add-topic-alerts/F15.2c-add-alert-controls-and-an-off-switch.md)** Add alert controls and an off switch (Frontend)
