# Design: screens, flows and display rules

From the code on 2026-12-24 (`frontend/src/App.tsx` and `frontend/src/pages/`). No designer worked on it and no
usability test has run.

## Screens

| Path | Screen | Who it's for |
| --- | --- | --- |
| `/` | Homepage: the three newest published findings with source, market, date and product idea; the last sweep time | Everyone |
| `/demo`, `/demo/finding/:id` | Sample board and sample finding pages, marked as made-up samples | Everyone |
| `/live` | The board: filters by several markets and categories, search, 50 findings at a time; saved views for signed-in readers | Everyone while `PRO_GATE` is off; Pro when on |
| `/finding/:id` | Finding page: every reader field, other sources, "Seen before", useful vote, report an error, save, PRD draft | As `/live` |
| `/trends` | Counts by category and severity; repeated problems by market and category | Summary for everyone; full trends as `/live` |
| `/corrections` | Every public correction | Everyone |
| `/saved` | Saved findings, with withdrawn ones listed apart | Signed in |
| `/pricing` | Free and Pro, with prices from the server | Shown only when the gate is on (footer link) |
| `/account` | Email choice and consent, markets and categories, password, plan and cancel, delete account | Signed in |
| `/sign-up`, `/sign-in`, `/auth/verify` | Emailed link, Google or password | Everyone |
| `/unsubscribe`, `/vote` | Email actions: unsubscribe in one click; confirm a vote from the email | Anyone with the link |
| `/admin` | Sweeps, members, cost, alerts, email runs, weekly metrics | Editors |
| `/admin/review` | Queue of held-back findings beside their source and check results; approve, edit, reject, withdraw; error reports; problem groups | Editors |
| `/privacy`, `/terms`, `/contact` | Draft legal pages, linked in the footer | Everyone |

## Who sees what

| What | Visitor | Signed in | Pro (gate on) | Editor |
| --- | --- | --- | --- | --- |
| Published findings, board, finding pages | Yes (gate off) | Yes (gate off) | Yes | Yes |
| Pending, rejected or withdrawn findings | No (404) | No | No | Review screen only |
| Editor fields (check reasons, review notes) | Never sent | Never sent | Never sent | Yes |
| Daily email | No | After ticking consent | After ticking consent | After ticking consent |

## The journey, end to end

1. **Sweep** (00:30 UTC). One search per category across five markets. Duplicates are merged and source pages
   opened. Claims are checked, and each finding is published or held for review with its reasons.
2. **Review** (the three hours before the email). The editor clears the queue at `/admin/review`. An alert reaches
   editors if the sweep failed or found nothing.
3. **Daily email** (03:30 UTC, catch-up 05:30). It holds up to 8 published findings, by severity with a mix of
   markets, chosen by each reader's markets and categories. Alert sections for saved views come first. Nobody gets
   two in a day.
4. **Reading.** From the email or the board to a finding page. There the reader can:
   - vote "useful";
   - report an error;
   - save the finding;
   - copy a PRD draft.
5. **Correction.** An editor's edit to a public finding needs a note, shown on the finding and on `/corrections`. A
   withdrawal removes the finding everywhere at once.

The browser journeys in [tests/e2e](../../tests/e2e/test_journeys.py) walk through steps 2 to 5 as a visitor, a
subscriber and an editor.

## Display rules

- **AI text is labelled** as AI-written, and findings are described as AI-gathered and possibly wrong (F6.1, F6.3).
- **Samples look like samples.** Placeholder companies ("Sample Wallet"), and the demo board is marked as samples
  (F2.3).
- **No pop-ups,** and no pricing shown while the product is free (F6.1).
- **Prices come from the server** and are the same on the pricing page, the checkout and the account page (F16.1).
- **Anything sensitive about a named company** is shown only after an editor approved it (F4.3).

## Design decisions and their trade-offs

| Decision | Gain | Cost |
| --- | --- | --- |
| Open board while free (`PRO_GATE` off) | Value is shown before sign-up (G3) | Nothing to sell until the gate is on |
| One daily email with alerts inside it | One consent, one-a-day limit and one unsubscribe cover everything | Alerts wait for the next morning |
| Filters kept in the page address | A filtered board can be shared by link | Long addresses |
| Editor review before the email | Held-back findings can still go out the same day | The editor has three hours |

## Known design gaps

- No usability test and no designer review.
- Screen-reader pass not done (F6.4c).
- Email not checked in Gmail and Outlook on phone and desktop (F8.1e).
