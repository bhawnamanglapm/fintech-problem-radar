# Fintech Problem Radar

An AI radar that finds recent, sourced fintech problems worldwide and turns each one into a product idea.

**Current state:** online since 24 December 2026 at https://fintech-problem-radar.onrender.com, not yet opened to beta readers. The [demo board](https://fintech-problem-radar.onrender.com/demo) shows 12 made-up samples; the [live board](https://fintech-problem-radar.onrender.com/live) opened with real findings researched and reviewed by hand. The radar looks for fintech problems in four categories across India, the US, the UK, the EU and Singapore. Each finding goes through AI checks, and any finding the checks hold back waits for an editor before it goes public. Members choose what they follow, get a daily email, and can unsubscribe or delete their account. Editors see corrections, metrics, AI cost and alerts. Over 600 backend tests and three browser journeys run on every pull request ([docs/release.md](docs/release.md)).

Not done yet, because each needs you: a first successful (paid) sweep (F1.4c, F3.1), the email domain (F1.5e), and the checks before beta ([docs/your-steps.md](docs/your-steps.md)). The plan covers the rest; see [What's changing](#whats-changing) and `plan/`.

## Stack

| Part | Choice |
| --- | --- |
| Backend | Python 3.12 with FastAPI, always running |
| Frontend | React with TypeScript, built with Vite |
| Database | MongoDB |
| AI | Claude with web search, one call per category (task F3.2) |
| Sign-in | The app's own: emailed link, Google or password; sessions kept in MongoDB |
| Email | Resend |
| Scheduled sweeps | GitHub Actions, calling the hosted backend |
| Payments | Razorpay, later (F16) |
| Hosting | Render: one web service runs the API and serves the built site. Database on MongoDB Atlas |

## First-time setup (Windows)

1. Install Python 3.12, Node.js 24 or newer LTS, Yarn, Git and MongoDB Community Server.
2. Open this folder in VS Code and install the recommended extensions.
3. In the terminal, run `.\setup.cmd`. It installs `backend\requirements-dev.txt`: the app's packages (`requirements.txt`, which is all Render installs) plus the test tools.
4. Fill in `backend\.env`: `ADMIN_EMAIL`, `ANTHROPIC_API_KEY` and `WEBHOOK_CRON_SECRET` (any long random text). Optional: `SWEEP_SEARCHES_PER_CATEGORY` (default 5), `SWEEP_ITEMS_PER_CATEGORY` (6) and `SWEEP_TIMEOUT_SECONDS` (300) limit what each sweep spends; lower them to spend less.
5. Run the task **Load sample findings** (Terminal > Run Task).
6. Press F5 and choose **Run the whole app**.

### Run the tests

With the backend running on 8001, run `.venv\Scripts\python -m pytest` in `backend` for the backend tests ([backend/tests/README.md](backend/tests/README.md)). Run `backend\.venv\Scripts\python -m pytest tests/e2e` in the project folder for the browser journeys ([tests/e2e/README.md](tests/e2e/README.md)). Neither costs anything: the tests can't reach the AI, the email service or any other site.

### Sign in on your computer

1. Open http://localhost:3000/sign-up and enter the email you put in `ADMIN_EMAIL`.
2. No email is sent locally until Resend is set up (task F1.5). Instead, copy the sign-in link printed in the backend terminal (`Sign-in link for …`) and open it.
3. Press **Sign in**. You land on the live board, signed in as admin.
4. Optional: on the Account page, add a password, so next time you can sign in without the link.

**Continue with Google** appears once `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` are set; `backend\.env.example` says how to get them.

| Address | What it is |
| --- | --- |
| http://localhost:3000 | The app |
| http://localhost:3000/demo | Sample findings |
| http://localhost:3000/admin | Sweeps and members, for ADMIN_EMAIL |
| http://localhost:8001/docs | API reference |

### Run a sweep without the admin page

Set a spending limit in the Claude Console first: each sweep costs money. With the backend running, in PowerShell:

```powershell
$secret = (Select-String -Path backend\.env -Pattern '^WEBHOOK_CRON_SECRET=(.+)$').Matches[0].Groups[1].Value
Invoke-RestMethod -Method Post -Uri http://localhost:8001/api/cron/sweep -Headers @{ Authorization = "Bearer $secret" }
```

It answers at once with a `sweep_id` and runs the sweep in the background. Without an email key, the digest emails that follow it are skipped.

## Email (Resend)

1. Create a free account at resend.com and an API key with sending access.
2. In `backend\.env`, set `RESEND_API_KEY` and `EMAIL_FROM=onboarding@resend.dev`.
3. Check it: in the `backend` folder, run `.venv\Scripts\python.exe send_test_email.py you@example.com` with the address of your Resend account. The test sender only reaches that address.
4. To email anyone else, add and verify a domain in Resend, then change `EMAIL_FROM`, for example to `Fintech Problem Radar <radar@yourdomain.com>`.

Resend's free plan allows 100 emails a day. If a limit is reached, that digest run stops, and the people it missed get their email at their next digest time.

## Put it online (Render and MongoDB Atlas)

`render.yaml` describes the whole app as one Render web service in Singapore. Render builds the React site, and FastAPI serves it from the same address as `/api`, so sign-in cookies need no extra setup. No key is in the file: Render asks for each one when the service is created.

**1. Database (MongoDB Atlas)**

1. At mongodb.com/atlas, create a **Free** cluster on AWS in Singapore.
2. Under **Database Access**, add a database user with a generated password.
3. Under **Network Access**, allow Render to connect: add the outbound IP addresses Render shows for the service, or `0.0.0.0/0` if you can't get them (the user's password then does all the protecting, so keep it long).
4. Under **Connect > Drivers**, copy the `mongodb+srv://…` string and put the user's password in it.

**2. App (Render)**

1. At render.com, choose **New > Blueprint** and pick this GitHub repository. Render reads `render.yaml`.
2. Fill in the values it asks for. `MONGO_URL` is the Atlas string; `APP_URL` and `CORS_ORIGINS` are both the service's address, for example `https://fintech-problem-radar.onrender.com`, with no trailing slash. If Render only shows the address after creating the service, set those two then and redeploy.
3. Wait for the first deploy, then open the address and sign in with `ADMIN_EMAIL`. Emails go out only once Resend is set (see above).

Render only asks for these values when the Blueprint is first created. A value added to `render.yaml` later must be added by hand under the service's **Environment**.

**3. Schedule and Google**

- Add `RADAR_URL` and `WEBHOOK_CRON_SECRET` to GitHub as described below.
- For Continue with Google, add `https://<your address>/api/auth/google/callback` as an authorized redirect URI on the Google client.

**Free or paid.** The Blueprint starts on Render's free plan. A free service sleeps after 15 minutes without visitors and takes about a minute to wake, and a sweep running when it sleeps is stopped and marked failed. The cheapest plan that stays on is $7 a month (Render's pricing page, December 2026); switch under the service's **Settings > Instance type**. The free Atlas cluster holds 512 MB and pauses after 30 days with no connections.

Every push to `main` redeploys the app.

## Scheduled sweep and daily email (GitHub Actions)

Two workflows drive the app:

- `.github/workflows/scheduled-sweep.yml` asks the backend to run one sweep a day, at 00:30 UTC (06:00 in India).
- `.github/workflows/daily-email.yml` asks it to send the daily email at 03:30 UTC (09:00 in India, 11:30 in Singapore). The three hours between them give editors time to review the findings the sweep held back. A catch-up run at 05:30 UTC sends only to people the first run missed, for example after a temporary email failure. Nobody gets more than one email a day, even if a run repeats.

Both need the app's public address, so they do nothing until the app is online (see above). Then, in the GitHub repository, go to **Settings > Secrets and variables > Actions** and add:

| Kind | Name | Value |
| --- | --- | --- |
| Variable | `RADAR_URL` | The app's address, for example `https://fintech-problem-radar.onrender.com` |
| Secret | `WEBHOOK_CRON_SECRET` | The same value as on the server |

To test them, open **Actions > Scheduled sweep** or **Actions > Daily email**, then **Run workflow**. GitHub may start scheduled runs some minutes late, and in a public repository it turns schedules off after 60 days with no activity in the repository; turn it back on from the Actions tab.

## Folders

| Folder | What it holds |
| --- | --- |
| `backend/lib/sweep.py` | AI prompt, web search, duplicate removal |
| `backend/models/schemas.py` | Data model; keep `frontend/src/lib/types.ts` in step |
| `backend/routers/` | API: sign-in, findings, account, admin, billing |
| `backend/lib/auth.py` | Sessions, sign-in links, passwords, rate limits |
| `backend/lib/digest.py` | Daily email |
| `backend/emailer.py` | Sends email through Resend |
| `.github/workflows/` | The scheduled sweep, the daily email, and the checks on every pull request (`ci.yml`) |
| `render.yaml` | How Render builds and runs the app |
| `tests/e2e/` | Browser journeys: a visitor, a subscriber and an editor |
| `frontend/src/pages/` | One file per page |
| `frontend/src/lib/constants.ts` | Category names, icons and colours |
| `docs/backlog.xlsx` | Features, tasks, subtasks and finding fields |
| `plan/` | The same backlog as Markdown: a file per feature, task and subtask |

## What's changing

| Now | Changes to | Task |
| --- | --- | --- |
| One AI call for all categories | One call per category; a failed category keeps its last results | F3.2 |
| AI prompt: India and South Asia slant, no new fields, no blocked topics | Five markets, new fields, no investment advice | F3.1 |
| Travel sample findings | Fintech samples | F2.3 |

## Changed from the travel radar so far

- The AI call uses Anthropic's own Python package, because `emergentintegrations` is not on the public package index.
- Sign-in is the app's own (emailed link, Google, password) instead of Clerk.
- Email goes through Resend and the schedule runs on GitHub Actions; Emergent's email service, scheduler and dev plugins are gone.
- The name, page text, emails and icons say Fintech Problem Radar; the travel photos and the travel design brief are gone.
- One web service runs the app: FastAPI serves the built site next to `/api`, and CORS no longer allows every site.
- `requirements.txt` lists only the 12 packages the app imports (it had 32); the test tools are in `requirements-dev.txt`.
- Categories are fintech: customer pain, regulation, outages and app failures, and industry. The AI prompt already defines them; daily trends count them in a category-to-count map.
- A finding can store market, confidence, a key date, a likely buyer, existing solutions and review status. The sweep fills them from task F3.1; public pages never receive the editor's fields.
- The 12 sample findings are fintech stories across every category and launch market. Their companies are placeholders ("Sample Wallet"), because the stories are made up.
- The AI prompt gives examples of what counts in each category, asks for the new fields (leaving unknown values empty), spreads stories across the five markets, and leaves out investment advice, price news and promotion.
- A sweep searches each category separately (4 searches) and tries a failed one once more; if a category still fails, the others are saved anyway. Each sweep records found and new findings per category and market.
- Regulation findings must link to an official regulator's own page, from a list of 15 bodies in [docs/official-sources.md](docs/official-sources.md). RBI and MAS ask for permission before their inner pages are linked, so their findings link to news reports until they agree ([drafts to send](docs/link-permission-requests.md)).
- Duplicates are caught by meaning as well as by title: links are compared without tracking codes, and the same story from another publisher within 14 days (same category, a shared company and shared words) is added to the first finding as an extra source instead of becoming a second finding. This check is free; it uses no AI call.
- Before a new finding is saved, the sweep opens its link once (safely: no private network addresses, 8 seconds, 1 MB) to confirm the page is live and when it was published. Dead links and stories older than 14 days are dropped; blocked pages, pages with no clear date and PDFs are saved for an editor to review. It obeys robots.txt and never opens the FCA's site, whose terms forbid bots ([consent request](docs/link-permission-requests.md)).
- A second, cheaper AI call (Claude Haiku 5.5 by default, `CHECK_MODEL`) compares each new finding with its page's text. A number, date or company the page doesn't support sends the finding to review with the reason; the page text is not stored.
- A finding goes live automatically only when its page check and claim check both passed, it makes no fraud, data breach, insolvency or misconduct claim about a named company (found by the same claim-check AI call and by a word list in code), and its market, confidence and buyer are filled. Everything else stays pending for an editor, with the reasons listed. Public pages and emails never show pending findings.
- A quality test set measures the checks: `quality.export_set` exports 50 real sweep findings for hand-labelling, and `quality.score` scores the claim-check model and prompt against the labels (published accuracy of 95% or more, no missed sensitive finding) and names the cheapest model that passes. It spends nothing without `--yes`. See [docs/quality-test-set.md](docs/quality-test-set.md).
- Every public page, count, filter, trend and email shows only published findings; pending, rejected and withdrawn ones are left out (a detail page answers 404). The email picks findings by when they were published, so one an editor approves later still goes out. The demo samples are seeded as published: rerun `seed.py` once on a database seeded earlier.
- Editors review findings through an admin-only API: a queue of pending findings with their check reasons, and approve, reject (with a reason), withdraw (with a reason) and edit actions. Every change is logged with who, what, when and why, and two editors can't overwrite each other.
- The review screen (/admin/review) shows each waiting finding beside its source link and check results, with edit fields and approve, reject and withdraw buttons; reject and withdraw ask for a reason. The menu shows how many findings wait.
- Public corrections (F5.4): editing a finding that has been public needs a correction note, shown on the finding and on `/corrections`; readers can report an error on any finding, and editors resolve reports on the review screen.
- Homepage (F6.1): the three newest published live findings with source, market, date and product idea; no demo fallback; no pricing while the product is free; findings described as AI-gathered and possibly wrong.
- Open board (F6.2): `PRO_GATE` (off by default) lets anyone browse published findings, finding pages and trends without an account while the product is free; lists load 50 at a time.
- Finding page (F6.3): every reader field from the plan (market, confidence, publisher and date, other sources, key date, buyer, existing solutions), AI-written text labelled, and a per-finding tab title and link preview written by the server.
- Accessibility checked with axe-core on every page (no problems found), with readable contrast, named form fields, a visible focus outline, a skip link and layouts that fit a 360-pixel phone; a screen-reader pass is still to do (docs/accessibility-check.md).
- The board filters by several markets and categories at once (a market choice includes Global findings), every filter is kept in the page address so a filtered board can be shared by link, and market replaces region everywhere.
- Every member, free or Pro, chooses the markets and categories their email covers (all five markets at first); more than one email a day stays Pro.
- The daily email holds up to 8 published findings by severity with a mix of markets, each with a two-line problem, source link, product idea and a link to its page; it never repeats a finding, and a quiet day gets a short note.
- One sweep a day at 00:30 UTC and one email a day at 03:30 UTC, leaving time for review; a repeated email run sends nobody a second email, and the emails-per-day setting is gone.
- Email failures (F8.3): every daily email is recorded; a temporary Resend failure is retried on the next run (up to 3 tries, same email, no duplicates); a Resend webhook at /api/webhooks/resend stops email to an address after a permanent bounce or spam complaint; emails carry one-click unsubscribe headers; the Admin page lists recent runs and unsent emails.
- Accounts and privacy (F9): the daily email is off until the person ticks an unticked box, and each choice (given or withdrawn, time, wording version, screen) is recorded; unsubscribing records the withdrawal; people can delete their account from the account page; draft privacy, terms and contact pages are linked in the footer (set CONTACT_EMAIL for the address they show).
- Feedback and analytics (F10): a "Was this useful?" vote on finding pages and in the daily email (email links ask to confirm); a few product events, tied to a browser or account only when the person allows analytics; and a weekly metrics table on the admin page. Definitions and targets: docs/metrics.md.
- Failure alerts to the editors (failed or empty sweep, failed email run, no sweep, AI limit), a /api/health check, AI cost per sweep with a monthly limit (MONTHLY_AI_LIMIT_USD), request limits on search, votes and unsubscribe, and backend/backup.py for backups; see docs/operations.md (F11)
- Tests that never reach the AI, email or any other site (backend/tests/README.md), browser journeys for a visitor, a subscriber and an editor (tests/e2e), CI on every pull request (.github/workflows/ci.yml), and release and rollback steps (docs/release.md) (F12)
- Problem history (F13): after each sweep one small AI call (CHECK_MODEL, counted in the sweep's cost and the monthly limit; skipped with no AI key) links new findings to earlier ones that describe the same problem. Editors can link, unlink, merge and rename groups in Review; finding pages show "Seen before" with the markets affected; Trends lists the problems seen most often, by market and category.
- PRD drafts (F14): a finding page's "PRD draft" box copies or downloads a Markdown starting PRD (problem, evidence, users, existing solutions, idea, risks, open questions), built only from the finding's saved fields, with no AI call. Facts link to the source; AI suggestions are marked Assumption; the template's questions are marked To check (docs/prd-template.md).
- Saved findings and alerts (F15): signed-in readers save findings from a finding page and find them under Saved findings. A bell on a saved view turns on an alert: new published findings that match go in the daily email under the view's name, taking at most 5 of its 8 places. Alerts never send an email of their own, so the daily email's consent, one-a-day limit and unsubscribe cover them.
- F16.1 (paid plan, engineering): Pro prices and plan names come from server settings (₹1 until you set them); cancelling keeps Pro until the paid period ends; Pro stays on while a failed renewal is retried; webhooks are de-duplicated and can't reopen an ended plan; billing is tested against a fake Razorpay. Price, what Pro includes and GST are your decisions: see docs/payments.md.
- Case study (F17): pm/ follows the travel case study's eight stages (discovery, product definition, design, planning, business case and launch, executive review, data, testing), built only from this repository's facts; gaps are marked OWNER INPUT NEEDED or Not measured. The test run of 2026-12-24 is recorded in pm/08-testing/results.
- Added the VS Code files, `setup.cmd`, a clearer `.env.example` and the `plan/` folder.

Never commit `backend/.env`.
