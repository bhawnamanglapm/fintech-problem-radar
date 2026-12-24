# Metrics and targets

The admin page shows these measures for the last 8 weeks (Monday to Sunday, UTC). The definitions below match the
code in `backend/lib/metrics.py`; change both together.

## Where the numbers come from

- **Readers and return rate** come from visit counts (`events`). A visit can be tied to a browser or account only
  when the person allowed analytics, so these two count only those people. Everyone else is counted in page views
  only.
- **Accounts, activation, votes and unsubscribes** come from the app's own records, so they count everyone.
- **Emails:** we don't measure opens or clicks. The daily email has no tracking images or tracking links.

## Measures

| Measure | Definition | Target (F10.4a) |
| --- | --- | --- |
| Weekly active readers | People who opened any page that week: browsers that allowed analytics, and accounts on them. Someone counted before and after signing in in the same week may count twice. | _to be set_ |
| Return rate | Of the weekly active readers of the week before, the share who were active again this week. | _to be set_ |
| Page views | Pages opened that week by anyone, with or without analytics consent. | _to be set_ |
| New accounts | Accounts created that week. Deleted accounts are not counted. | _to be set_ |
| Activation | Of the accounts created that week, the share that turned the daily email on or voted on a finding within 7 days. Recent weeks rise as their 7 days run out. | _to be set_ |
| Useful votes | Votes on findings last cast or changed that week, on the site or from the email. | _to be set_ |
| Useful rate | Of those votes, the share that said yes. | _to be set_ |
| Unsubscribes | Times someone stopped the daily email that week: email link, one-click button or account page. Stops after a bounce or spam complaint are not counted. | _to be set_ |

## Still to decide

- **F10.4a:** a target for each measure above.
- **F10.4b:** the return rate that counts as "people returning regularly": it decides when the paid plan (F16)
  is switched on. Say over how many weeks it must hold, for example "at least X% for 4 weeks in a row".

## Events recorded

| Event | When |
| --- | --- |
| `page_viewed` | A page opens (the path only, never the query string) |
| `sign_up_started` | Someone asks for a sign-up link, or presses Continue with Google on the sign-up page |
| `account_confirmed` | The sign-in that created an account |
| `preferences_saved` | Preferences saved, on the account page or the first-screen email question |
| `finding_clicked` | A finding card on the board is opened |
| `vote` | A useful vote is saved, on the finding page or confirmed from an email |
| `prd_exported` | A PRD draft is copied or downloaded from a finding page (F14) |
| `unsubscribe` | The unsubscribe page stopped the email. One-click unsubscribes from mail apps don't load the site; they appear in the Unsubscribes measure, which reads the consent history. |

Events are deleted after about 13 months. An account's events are deleted with the account.
