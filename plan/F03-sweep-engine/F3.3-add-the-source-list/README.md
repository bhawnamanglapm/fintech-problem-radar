# F3.3 Add the source list

- **Feature:** [F3 Sweep engine](../../F03-sweep-engine.md)
- **Priority:** Must
- **Done when:** Regulation findings link to an official regulator address on the list
- **Depends on:** [F3.2 Sweep each category separately](../../F03-sweep-engine/F3.2-sweep-each-category-separately/README.md)
- **Code:** New. Main files: backend/lib/sources.py, sweep.py, docs/official-sources.md, docs/link-permission-requests.md, tests/test_sources.py

_Copied from `docs/backlog.xlsx` on 2026-12-23. Keep the two in step when you change either._

## Subtasks

| ID | Subtask | Area | Status |
| --- | --- | --- | --- |
| [F3.3a](F3.3a-list-official-sources-rbi-sebi-npci-federal.md) | List official sources: RBI, SEBI, NPCI, Federal Reserve, OCC, CFPB, FCA, PSR, Bank of England, EBA, ECB, MAS, plus European Commission, ESMA and FATF | Content | Done |
| [F3.3b](F3.3b-check-each-site-s-terms-and-how-it-can-be-accessed.md) | Check each site's terms and how it can be accessed | Content | Done |
| [F3.3c](F3.3c-give-each-category-search-the-official-sources.md) | Give each category search the official sources for every market | Backend | Done |
| [F3.3d](F3.3d-reject-regulation-items-whose-link-is-not-on-the.md) | Reject regulation items whose link is not on the official list | Backend | Done |
| [F3.3e](F3.3e-send-the-link-permission-requests-to-rbi-and-mas.md) | Send the link-permission requests to RBI and MAS, the notice to SEBI and the automated-check consent request to the FCA (drafts in docs/link-permission-requests.md); when RBI or MAS agree, set its linking to allowed in sources.py, and when the FCA agrees, set its automated to allowed. Also read NPCI's and FATF's terms in a browser | Content | To do |
