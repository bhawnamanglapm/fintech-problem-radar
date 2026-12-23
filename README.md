# Fintech Problem Radar

An AI radar that finds recent, sourced fintech problems worldwide and turns each one into a product idea.

**Current state:** built from the Travel Problem Radar code and running locally under the fintech name. The categories and the AI prompt still say travel, and the app isn't hosted yet. The plan covers both; see [What's changing](#whats-changing) and `plan/`.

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
| Hosting | Not chosen yet: an always-on Python server and a hosted MongoDB (task F1.5a) |

## First-time setup (Windows)

1. Install Python 3.12, Node.js 24 or newer LTS, Yarn, Git and MongoDB Community Server.
2. Open this folder in VS Code and install the recommended extensions.
3. In the terminal, run `.\setup.cmd`.
4. Fill in `backend\.env`: `ADMIN_EMAIL`, `ANTHROPIC_API_KEY` and `WEBHOOK_CRON_SECRET` (any long random text).
5. Run the task **Load sample findings** (Terminal > Run Task).
6. Press F5 and choose **Run the whole app**.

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

## Scheduled sweeps (GitHub Actions)

`.github/workflows/scheduled-sweep.yml` asks the backend to run a sweep at 00:30, 05:30, 10:30, 15:30 and 20:30 UTC. It needs a public backend address, so it does nothing until the app is hosted (task F1.5a). Then, in the GitHub repository, go to **Settings > Secrets and variables > Actions** and add:

| Kind | Name | Value |
| --- | --- | --- |
| Variable | `RADAR_URL` | The backend's public address, for example `https://radar.example.com` |
| Secret | `WEBHOOK_CRON_SECRET` | The same value as on the server |

To test it, open **Actions > Scheduled sweep > Run workflow**. GitHub may start scheduled runs some minutes late, and in a public repository it turns schedules off after 60 days with no activity in the repository; turn it back on from the Actions tab.

## Folders

| Folder | What it holds |
| --- | --- |
| `backend/lib/sweep.py` | AI prompt, web search, duplicate removal |
| `backend/models/schemas.py` | Data model; keep `frontend/src/lib/types.ts` in step |
| `backend/routers/` | API: sign-in, findings, account, admin, billing |
| `backend/lib/auth.py` | Sessions, sign-in links, passwords, rate limits |
| `backend/lib/digest.py` | Daily email |
| `backend/emailer.py` | Sends email through Resend |
| `.github/workflows/` | The scheduled sweep |
| `frontend/src/pages/` | One file per page |
| `frontend/src/lib/constants.ts` | Category names, icons and colours |
| `docs/backlog.xlsx` | Features, tasks, subtasks and finding fields |
| `plan/` | The same backlog as Markdown: a file per feature, task and subtask |

## What's changing

| Now | Changes to | Task |
| --- | --- | --- |
| Not hosted | An always-on Python server and a hosted MongoDB | F1.5a |
| One AI call for all categories | One call per category; a failed category keeps its last results | F3.2 |
| Travel categories and AI prompt | Fintech | F2.1, F3.1 |

## Changed from the travel radar so far

- The AI call uses Anthropic's own Python package, because `emergentintegrations` is not on the public package index.
- Sign-in is the app's own (emailed link, Google, password) instead of Clerk.
- Email goes through Resend and the schedule runs on GitHub Actions; Emergent's email service, scheduler and dev plugins are gone.
- The name, page text, emails and icons say Fintech Problem Radar; the travel photos and the travel design brief are gone.
- Added the VS Code files, `setup.cmd`, a clearer `.env.example` and the `plan/` folder.

Never commit `backend/.env`.
