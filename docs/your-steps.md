# Your steps: the tasks left

Everything that code can do is built. Each task left needs something only you can give: an account, a key, money, a
decision, a legal review or real people. Tasks already done are marked below; `plan/` has the current count.

Do them roughly in this order. Each part needs the one before it. Where a longer guide already exists, the step
links to it rather than repeating it.

After each task, mark it Done in `docs/backlog.xlsx` (or tell Claude, who keeps `plan/` in step).

---

## Part 1: Put it online

### F1.3a Create the deployment and its own database

1. **Atlas** (mongodb.com/atlas): create a **Free** cluster on AWS in **Singapore**.
2. **Database Access:** add a database user with a generated password. Keep the password.
3. **Connect > Drivers:** copy the `mongodb+srv://…` string and put the password in it. This is `MONGO_URL`.
4. **Render** (render.com): choose **New > Blueprint** and pick the `fintech-problem-radar` repository. Render reads
   `render.yaml` and creates one web service in Singapore, on the free plan.
5. Fill in the values Render asks for (see F1.3b for each one). Set `MONGO_URL` from step 3.
6. **Atlas > Network Access:** add the outbound IP addresses Render shows for the service. If you can't find them,
   add `0.0.0.0/0`; the long password then does all the protecting.
7. Wait for the first deploy to finish.

**Done when:** the service's address opens the home page.
**Guide:** README, "Put it online".

### F1.3b Set the keys, outside the repo

Never put a key in a file in this repository. Keys go in only two places: Render's **Environment** page, and
GitHub's **Settings > Secrets and variables > Actions**.

| Setting | Where to get it | Where it goes |
| --- | --- | --- |
| `MONGO_URL` | Atlas, F1.3a step 3 | Render |
| `APP_URL`, `CORS_ORIGINS` | The service's address, e.g. `https://fintech-problem-radar.onrender.com`, no trailing slash | Render (both the same) |
| `ADMIN_EMAIL` | The email you will sign in with; it gets the admin page | Render |
| `ANTHROPIC_API_KEY` | Claude Console > API keys. **Set a spending limit first** (F1.4c) | Render |
| `WEBHOOK_CRON_SECRET` | Make one: in `backend`, run `.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"` | Render **and** GitHub secret, same value |
| `RESEND_API_KEY` | resend.com > API Keys > Create (sending access) | Render |
| `EMAIL_FROM` | `onboarding@resend.dev` until F1.5e | Render |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Google Cloud console > APIs & Services > Credentials > OAuth client ID > Web application. Redirect URI: `APP_URL` + `/api/auth/google/callback`. Optional: leave empty to hide the Google button | Render |
| `RADAR_URL` | The same address as `APP_URL` | GitHub **variable** (not secret) |

Render doesn't ask for these, so add them by hand under the service's **Environment**:

| Setting | What to put |
| --- | --- |
| `MONTHLY_AI_LIMIT_USD` | A dollar amount a month. Empty means 30, a starting guess. Change it after F1.4c |
| `ALERT_EMAIL` | Where failure alerts go. Empty sends them to `ADMIN_EMAIL` |
| `CONTACT_EMAIL` | The address the Contact and Privacy pages show |

**Done when:** you can sign in on the live site with `ADMIN_EMAIL` and open `/admin`.

### F1.3d Connect the web address

1. For now, use the `onrender.com` address Render gave the service. It is already live from F1.3a.
2. A custom domain is optional and costs money. If you buy one later: Render > the service > **Settings > Custom
   Domains**, add it, set the DNS records Render shows, then change `APP_URL`, `CORS_ORIGINS`, `RADAR_URL` and the
   Google redirect URI to the new address.

**Done when:** the address you chose opens the site over https.

### F1.5e Verify a sending domain in Resend

Done 2026-12-25: email is sent from an address on `pehchanthetraveller.com`, already verified in Resend, and a second
address received the sign-in email. **Still open before a wider launch:** the bounce webhook (step 3). Resend's free
plan allows one webhook, and the travel radar uses it; a separate Resend account for this project would fix that.

1. Resend > **Domains > Add domain**, then add the DNS records it shows at your domain's DNS provider.
2. When Resend shows the domain as verified, change `EMAIL_FROM` on Render, e.g.
   `Fintech Problem Radar <radar@yourdomain.com>`.
3. Resend > **Webhooks**: point one at `APP_URL/api/webhooks/resend`, sending `email.bounced` and
   `email.complained`. Put its signing secret (`whsec_…`) in `RESEND_WEBHOOK_SECRET` on Render.
4. Send a test: in `backend`, run `.venv\Scripts\python.exe send_test_email.py someone@else.com`.

**Done when:** an address outside your Resend account receives the test email.

### F11.3d Set up backups and test one restore

**When:** just before you invite beta readers (F12.4d), not now. Decided 2026-12-25: until real people sign up, little
in the database would be lost. The demo samples reload by themselves, and the 10 starter findings are in
`backend/starter_findings.json`; only editors' changes to them would need redoing. Once members join, their accounts,
email choices, consent records, votes and saved findings can't be recreated.

1. Decide where backups run and are kept: Atlas's own backups if your plan has them, or `backend/backup.py dump` run
   on a schedule from a private computer. **Never** keep backups in this repo or in GitHub Actions: they hold
   members' emails.
2. Take one: in `backend`, with `MONGO_URL` pointing at Atlas, run
   `.venv\Scripts\python.exe backup.py dump D:\radar-backups\first`.
3. Check it against MongoDB on your own computer: first run `$env:MONGO_URL='mongodb://localhost:27017'`, then
   `.venv\Scripts\python.exe backup.py check D:\radar-backups\first`. It restores into a scratch database, compares
   every document and deletes the scratch copy. A read-and-write user on Atlas can't delete a database, so the check
   would fail there.
4. Write the date of the check in `docs/operations.md`, under Backups.

**Done when:** `backup.py check` passes on a real backup.
**Guide:** `docs/operations.md`, "Backups".

---

## Part 2: The first paid AI runs

Every step here spends money on the Claude API, so none of it runs until you buy credits.

### Until then: a daily research task fills the review queue (changed 2026-12-25)

A scheduled Claude task researches new findings every morning. It uses your Claude plan, not API credits.

1. **About 7:00 am India time:** the task looks for stories from the last 14 days, opens each source page, and pushes
   `research/YYYY-MM-DD.json` to the `findings-inbox` branch. The branch is public, like the rest of the repo.
2. **That push starts the "Import findings" workflow** (`.github/workflows/import-findings.yml`), which sends the file
   to the live site. The site applies the sweep's rules (`backend/research.py`): official sources for regulation, no
   repeats, nothing more than 14 days old, and the page must open.
3. **You approve, from your phone if you like.** When a batch adds findings, each address in `ADMIN_EMAIL` that has an
   account gets one email with everything waiting. **Approve** and **Reject** open a page that asks you to confirm; no
   sign-in needed. The links work for 7 days, so don't forward the email. The same findings wait in
   **Admin > Review**. There is nothing to merge and no redeploy.
   - **Several at once:** on **Admin > Review**, tick **Select all**, or **Select safe** for only the ones that matched
     their source, then **Approve selected**.
   - **What the labels mean:** each morning Claude opens every source page again and marks the finding *Safe to approve*
     or *Needs a fix* (with what to change); stories the source doesn't support are left out. It is Claude checking its
     own research, so still open the source for anything sensitive.
   - **On a notification:** turn it on once per phone at **Admin > Notifications on this device**. On Android and
     computers, Approve and Reject on the notification act at once. iPhones show no buttons: tap it to open the
     finding. On iPhone, first add the site to the Home Screen from Safari and open it from there.
   - **In the Claude app:** open the daily task's chat and reply, for example, "approve 1, 3, reject 2". Claude pushes
     your choices to `findings-inbox`, and the "Apply decisions" workflow sends them to the site. They are recorded as
     "reply in the Claude app", and the choices are visible in the public repo. The automatic claim
   check has not run on them, so compare each claim with its source page first, as was done for Avant.
4. **To pause it,** turn the task off in Claude's scheduled tasks. It keeps working after the first paid sweep, so turn
   it off then if you don't want both.
5. **Optional: pause the daily paid sweep.** Without credits, the 00:30 UTC sweep fails every day and emails an alert.
   It costs nothing, but to stop the noise: GitHub > **Actions > Scheduled sweep > ... > Disable workflow**. Turn it
   back on when you buy credits.

This replaces the earlier choice to research only when asked. Approving every finding by hand still takes your time, so
it is a way to keep the board current before beta, not the way the product will run.

Not chosen: **free regulator news feeds.** They give headlines and links only, with no summaries, severity or product
ideas. RBI, MAS and NPCI also need permission before the site links to them (F3.3e).

### Before beta: buy a little credit and start small

Paid sweeps are the product readers would get, and they are the only way to finish F1.4c, F3.1e, F4.2d, F4.4a,
F4.4d and F12.4a. Start them small, then size the limit from a real sweep's cost:

1. On Render, under **Environment**, set:
   - `SWEEP_SEARCHES_PER_CATEGORY=2` (the default is 5)
   - `SWEEP_ITEMS_PER_CATEGORY=4` (the default is 6)
   - `MONTHLY_AI_LIMIT_USD=5`, a low starting cap
2. **What's known about the cost:** web search is $10 per 1,000 searches (`backend/lib/costs.py`). At 2 searches in
   each of the 4 categories, a sweep makes up to 8 searches, about $0.08; daily for a month, up to about $2.40.
   Token costs come on top and aren't known until a real sweep runs.
3. Buy a small amount of credit in the Claude Console, then do F1.4c below. The admin page shows what that sweep
   cost; set `MONTHLY_AI_LIMIT_USD` from it.
4. If the findings look too thin, raise the two sweep settings one step at a time and watch the cost per sweep.

### F1.4c Set a spending limit, then run one real sweep

1. Claude Console > **Billing / Limits**: set a monthly spending limit you are comfortable with. Also make sure web
   search is allowed for your organization.
2. Sign in on the live site, open `/admin` and press **Run sweep now**. You can also run the **Scheduled sweep**
   workflow in GitHub > Actions > Run workflow.
3. Wait for it to finish, then check the admin page: the sweep's status, how many findings it saved or held, and
   **what it cost**.
4. Set `MONTHLY_AI_LIMIT_USD` on Render from that cost: one sweep a day is about 30 sweeps a month, plus room for
   re-runs.

**Done when:** one sweep finished and its findings appear on the live board or in the review queue.

### F3.1e One paid test sweep: check every category

Use the sweep from F1.4c, or run one more.

1. On `/live`, click each category: Customer pain, Regulation, Outages & app failures, Industry. Each should have
   findings.
2. Check each finding names a market (India, US, UK, EU, Singapore or Global).
3. Make sure nothing is about travel. The prompts came from the travel radar.

**Done when:** all four categories came back, with markets, and nothing is about travel.

### F4.2d Run the live claim test

This makes 4 Haiku calls, a few cents.

1. On your computer, put `ANTHROPIC_API_KEY` in `backend\.env`.
2. In `backend`, in PowerShell: `$env:RUN_PAID_TESTS="1"; .venv\Scripts\python.exe -m pytest tests/test_claims_live.py -n 0`

**Done when:** it passes. It checks that the AI catches a made-up number and company, and flags a misconduct claim as
sensitive.

### F4.4a Label 50 findings

This needs at least 50 real findings, so run it after about a week of daily sweeps.

1. In `backend`, with `MONGO_URL` pointing at Atlas: `.venv\Scripts\python.exe -m quality.export_set`.
   This writes `backend\quality\set.csv`.
2. Open it in Excel. For each row, read the page at `source_url` and fill in `matches_source` (yes or no),
   `wrong_fields`, `sensitive` and `notes`.
3. Save as CSV, keeping the column names.

**Done when:** all 50 rows have `matches_source` filled in.
**Guide:** `docs/quality-test-set.md`, steps 1 to 3.

### F4.4d Compare Haiku and Sonnet

1. See the cost first, which spends nothing:
   `.venv\Scripts\python.exe -m quality.score --model claude-haiku-5-5 --model claude-sonnet-5-6`
2. Run it for real by adding `--yes`.
3. Pick the cheapest model that reaches the target: 95% of the findings the checks let through match their source.
   Set it as `CHECK_MODEL` on Render.

**Done when:** `CHECK_MODEL` is set to the model the scores support.
**Guide:** `docs/quality-test-set.md`, step 4.

---

## Part 3: Check it works for real

### F8.1e Check the email in Gmail and Outlook

This needs F1.5e, so email reaches any address.

1. Sign up on the live site with a Gmail address and with an Outlook address.
2. Wait for the next daily email (03:30 UTC), or run **Daily email** in GitHub > Actions.
3. Open each on a phone and on a computer. Check the layout, that the links and vote buttons work, and that it
   isn't in spam. Then try **Unsubscribe**.

**Done when:** it reads well in all four places and unsubscribe works.

### F6.4c Accessibility: one screen-reader pass

The automated check is done (no problems, 2026-12-24). The manual pass is left.

1. Install NVDA, which is free: nvaccess.org/download.
2. With NVDA on, open the live site and go through the table in the guide: skip link, headings, cards, filters,
   finding page, the "Report an error" dialog.
3. Write down anything skipped, read in a confusing order, or read without a name, and send it to Claude to fix.

**Done when:** the pass is done and anything it found is fixed.
**Guide:** `docs/accessibility-check.md`, part 2.

### F12.4a Three scheduled sweeps in a row

1. After F1.3b, the sweep runs by itself at 00:30 UTC (06:00 in India).
2. For three days, check the admin page each morning: each sweep finished, and an alert email came for anything
   that failed.
3. If any sweep failed with no alert, tell Claude.

**Done when:** three daily sweeps ran in a row, and no failure went unnoticed.

### F12.4c Test going back to the previous version

Done: the git half on 2026-12-24 and the Render half on 2026-12-25. To do it again:

1. On a quiet day: Render > the service > **Deploys**, click **Rollback** on the deploy before the latest, and
   confirm.
2. Check the site still works.
3. Turn automatic deploys back on: the rollback turns them off. Do it in the service's **Settings**.

**Done when:** one rollback worked and automatic deploys are back on.
**Guide:** `docs/release.md`, "Go back to the previous version".

### Also before launch (no task number)

- **Require the checks:** GitHub > Settings > Branches > add a rule for `main` that requires **Tests and build**.
  See `docs/release.md`, "Require the checks".
- **Uptime monitor:** point a free uptime monitor at `APP_URL/api/health`, and have it alert on errors and on
  `"status":"degraded"`. See `docs/operations.md`, "Health check".
- **Request limits on Render:** done 2026-12-24 in code; they now use the address Cloudflare sets. See
  `docs/operations.md`, "Request limits".
- **Free plan sleep:** Render's free service sleeps after 15 idle minutes, and a sweep running when it sleeps fails.
  If sweeps fail this way, the plan that stays on is $7 a month (Render's pricing, December 2026).

---

## Part 4: People, letters and legal

### F3.3e Send the regulator letters, and read two sites' terms

1. Open `docs/link-permission-requests.md`. Fill in the [brackets] in each draft.
2. Send each one through the contact route on that body's policy page: RBI, MAS and NPCI (link permission), SEBI (notice
   only) and the FCA (consent for the automated link check).
3. When RBI, MAS or NPCI says yes, tell Claude: its `linking` changes to allowed in `backend/lib/sources.py`. When the FCA
   says yes, its `automated` changes to allowed.
4. Done 2026-12-24: NPCI's and FATF's terms were read and noted in `docs/official-sources.md`. NPCI needs permission.

**Done when:** all five are sent. The replies can come later.

### F9.4a Legal review of privacy, terms and contact

The pages are written and live as drafts: `/privacy`, `/terms`, `/contact`.

1. Ask a lawyer to review the three pages, including:
   - the consent wording for the daily email and alerts;
   - Pro, cancellation and refunds (after F16.1a);
   - the disclaimer that nothing is legal or investment advice.
2. Ask about the ESMA disclaimer too. ESMA's notice says summarised ESMA material must carry one (see
   `docs/official-sources.md`).
3. Send Claude the changes. The pages are in `frontend/src/pages/Legal.tsx`.

**Done when:** the reviewed text is live and the "Draft" note is removed.

### F12.5a Choose the first readers

1. Read the suggestions in `docs/beta-readers.md`, then decide who (for example 10 to 20 people) and where to reach
   them.

**Done when:** you have a list of names and where to find them.

### F12.5b Invite them and keep a list

1. Edit the draft invite in `docs/beta-readers.md` and send it yourself.
2. Keep the "who agreed" list in a private spreadsheet, **not** in this public repo: it holds names and emails.

**Done when:** the invites are sent and the list is kept.

### F12.4d Release to beta users first

1. Keep `PRO_GATE=off`, so beta readers can use everything without paying.
2. Take a backup and test the restore (F11.3d) first, so the first backup is of data worth keeping and the restore is
   proven before anyone depends on it.
3. Send the readers the site's address once F11.3d, F12.4a and F12.4c are done.
4. Collect their feedback: the votes on findings, error reports, and replies to your invite.

**Done when:** the beta readers are using the live site.

### F12.4e Update the README's current state

1. Once the site is live and sweeping, tell Claude the address and the launch date. Claude rewrites the README's
   "current state" section.

**Done when:** the README describes the live app.

---

## Part 5: Decisions

### F10.4a A target for each metric

1. Open `docs/metrics.md`, "Measures". For each one (weekly active readers, return rate, page views, new accounts,
   activation, useful votes, useful rate, unsubscribes) write a target and by when. Use the numbers from the first weeks of beta to set them.

**Done when:** every measure has a target.

### F10.4b The return rate that unlocks charging

1. Decide what counts as "people returning regularly", for example "at least X% of members come back each week, for
   4 weeks in a row". The admin page shows the weekly return rate.

**Done when:** the rule is written in `docs/metrics.md`. Payments (F16) switch on only once it holds.

### F16.1a Pro price, currency and scope

Decide each point in `docs/payments.md`, "F16.1a: decisions for you":

1. The monthly and yearly prices. Both are ₹1 now.
2. What Pro includes, and what stays free.
3. Grace on a failed renewal. Now, Pro stays on while Razorpay retries.
4. The refund policy (it goes in the terms, so do F9.4a after this).
5. Whether to sell outside India.
6. GST registration: check with a chartered accountant first.

Then:

- Set `PRO_MONTHLY_PAISE`, `PRO_YEARLY_PAISE`, `PRO_MONTHLY_NAME` and `PRO_YEARLY_NAME` on Render, in paise
  (₹199 = 19900).
- Run one test-mode payment with Razorpay test keys: pay, cancel and refund. See `docs/payments.md`, F16.1d.
- Set `PRO_GATE=on` only when F10.4b holds and you are ready to charge.

**Done when:** the prices and scope are set and one test-mode payment journey worked.
