# Fintech Problem Radar

An AI radar that finds recent, sourced fintech problems worldwide and turns each one into a product idea.

**Current state:** this is the Travel Problem Radar code, prepared to run locally. The pages, categories and AI prompt still say travel, sign-in still uses Clerk, and email and the scheduled sweep still use Emergent. The plan replaces all of these; see [What's changing](#whats-changing) and `plan/`.

## Stack

| Part | Choice |
| --- | --- |
| Backend | Python 3.12 with FastAPI, always running |
| Frontend | React with TypeScript, built with Vite |
| Database | MongoDB |
| AI | Claude with web search, one call per category (task F3.2) |
| Sign-in | The app's own: emailed link, Google or password (task F1.6, replacing Clerk) |
| Email | Resend (task F1.5, replacing Emergent) |
| Scheduled sweeps | GitHub Actions (task F1.5, replacing Emergent) |
| Payments | Razorpay, later (F16) |
| Hosting | Not chosen yet: an always-on Python server and a hosted MongoDB (task F1.5a) |

## First-time setup (Windows)

1. Install Python 3.12, Node.js 24 or newer LTS, Yarn, Git and MongoDB Community Server.
2. Open this folder in VS Code and install the recommended extensions.
3. In the terminal, run `.\setup.cmd`.
4. Fill in `backend\.env`: `ADMIN_EMAIL`, `ANTHROPIC_API_KEY` and `WEBHOOK_CRON_SECRET` (any long random text). Leave the Clerk keys empty.
5. Run the task **Load sample findings** (Terminal > Run Task).
6. Press F5 and choose **Run the whole app**.

**Until the app's own sign-in is built (task F1.6), the pages don't open:** they wait for Clerk, which this project no longer uses. The backend works, and http://localhost:8001/docs opens.

| Address | What it is |
| --- | --- |
| http://localhost:3000 | The app (after F1.6) |
| http://localhost:3000/demo | Sample findings (after F1.6) |
| http://localhost:3000/admin | Sweeps and members, for ADMIN_EMAIL (after F1.6) |
| http://localhost:8001/docs | API reference |

### Run a sweep without the admin page

Set a spending limit in the Claude Console first: each sweep costs money. With the backend running, in PowerShell:

```powershell
$secret = (Select-String -Path backend\.env -Pattern '^WEBHOOK_CRON_SECRET=(.+)$').Matches[0].Groups[1].Value
Invoke-RestMethod -Method Post -Uri http://localhost:8001/api/cron/sweep -Headers @{ Authorization = "Bearer $secret" }
```

It answers at once with a `sweep_id` and runs the sweep in the background. Without an email key, the digest emails that follow it are skipped.

## Folders

| Folder | What it holds |
| --- | --- |
| `backend/lib/sweep.py` | AI prompt, web search, duplicate removal |
| `backend/models/schemas.py` | Data model; keep `frontend/src/lib/types.ts` in step |
| `backend/routers/` | API: findings, account, admin, billing |
| `backend/lib/digest.py` | Daily email |
| `frontend/src/pages/` | One file per page |
| `frontend/src/lib/constants.ts` | Category names, icons and colours |
| `docs/backlog.xlsx` | Features, tasks, subtasks and finding fields |
| `plan/` | The same backlog as Markdown: a file per feature, task and subtask |

## What's changing

| Now | Changes to | Task |
| --- | --- | --- |
| Clerk sign-in (`clerk_auth.py`, `@clerk/react`) | The app's own sign-in: emailed link, Google, password | F1.6 |
| Emergent email (`backend/emailer.py`) | Resend | F1.5 |
| Emergent scheduler (`.emergent/crons.yml`) | GitHub Actions calling `/api/cron/sweep` | F1.5 |
| One AI call for all categories | One call per category; a failed category keeps its last results | F3.2 |
| Travel wording, categories and prompt | Fintech | F1.2, F2.1, F3.1 |

## Changed from the travel radar so far

- The AI call uses Anthropic's own Python package, because `emergentintegrations` is not on the public package index.
- Added the VS Code files, `setup.cmd`, a clearer `.env.example` and the `plan/` folder.

Never commit `backend/.env`.
