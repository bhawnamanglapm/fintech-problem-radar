# Fintech Problem Radar

An AI radar that finds recent, sourced fintech problems worldwide and turns each one into a product idea.

**Current state:** this is the Travel Problem Radar code, prepared to run locally. The pages, categories and AI prompt still say travel. Changing them is feature F1 to F3 in `docs/backlog.xlsx`.

## First-time setup (Windows)

1. Install Python 3.12, Node.js 24 or newer LTS, Yarn, Git and MongoDB Community Server.
2. Open this folder in VS Code and install the recommended extensions.
3. In the terminal, run `.\setup.cmd`.
4. Fill in `backend\.env`. MongoDB and the two Clerk keys are needed before any page opens.
5. Run the task **Load sample findings** (Terminal > Run Task).
6. Press F5 and choose **Run the whole app**.

| Address | What it is |
| --- | --- |
| http://localhost:3000 | The app |
| http://localhost:3000/demo | Sample findings |
| http://localhost:3000/admin | Sweeps and members (sign in with ADMIN_EMAIL) |
| http://localhost:8001/docs | API reference |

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

## Changed from the travel radar

- The AI call uses Anthropic's own Python package, because `emergentintegrations` is not on the public package index.
- Added the VS Code files, `setup.cmd` and a clearer `.env.example`.

## Still depends on Emergent

Email sending (`backend/emailer.py`) and the scheduled sweep (`.emergent/crons.yml`). Choose replacements before release if you host elsewhere.

Never commit `backend/.env`.
