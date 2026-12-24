# Browser journeys (F12.2)

Three tests drive a real Chrome window through the site the way people use it. They are free: no AI call, no email
sent, and the browser opens no site outside your computer.

| Test | The journey |
| --- | --- |
| `test_visitor_browses_filters_opens_a_finding_and_its_source` | Home page, then "Try the demo". Search, filter by category, open a finding, then open its source in a new tab. |
| `test_subscriber_signs_up_consents_sets_preferences_unsubscribes_and_deletes` | Sign-up form, then the link from the email. Agree to emails on the first screen, change preferences, use the unsubscribe link, then delete the account. |
| `test_editor_approves_edits_and_withdraws_a_finding` | An editor approves a pending finding, edits it with a public correction note, then withdraws it. It also times the withdrawal (see below). |

## Run them

1. Start the backend on 8001, with empty AI and email keys so nothing can cost money or send mail:
   ```
   cd backend
   set ANTHROPIC_API_KEY=
   set RESEND_API_KEY=
   .venv\Scripts\python -m uvicorn server:app --port 8001
   ```
2. In another window, from the project folder:
   ```
   backend\.venv\Scripts\python -m pytest tests/e2e -q
   ```

The tests start the Vite dev server on port 3000 if nothing is running there, and stop it afterwards. They use the
Chrome installed on your computer, so there is no browser download.

## Settings

| Variable | Default | What it does |
| --- | --- | --- |
| `E2E_BASE_URL` | `http://localhost:3000` | The site to test. When set, the tests don't start Vite. |
| `E2E_BROWSER_CHANNEL` | `chrome` | The browser to use: `chrome`, `msedge`, or `chromium` (that one needs `playwright install chromium`). |
| `E2E_HEADED` | off | Set to `1` to watch the browser. |

## What the tests do to the database

The tests write to the database named in `backend/.env`. They add their own accounts (`e2e-…@example.com`) and
findings (titles start with `e2e`), and remove them afterwards, with any review history and error reports.

A sign-in link is made the way the server makes one: the test writes the hashed token straight into the database
instead of reading an email.

The test browser answers analytics calls (`/api/events`) itself, so test visits are never counted. Anything else
outside the computer is blocked. A finding's source link goes to `source.example`, and the browser shows a stand-in
page for it.

## Withdrawal time (F12.4b)

The editor test measures the time from opening the review page to the finding leaving the public site. The test
fails if it takes more than 5 minutes. Run it with `-s` to see the time:

```
backend\.venv\Scripts\python -m pytest tests/e2e -q -s -k editor
```

On 2026-12-24 on a local computer it took 3.3 seconds. That is a script clicking. A person reading the finding and
writing the reason will take longer, but most of the 5 minutes is left for that.
