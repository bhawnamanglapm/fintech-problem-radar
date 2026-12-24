# Stakeholders and responsibilities

> **Stage 4 of 8.** A one-person product: the owner, Bhawna Mangla, decides and runs it; Claude (Claude Code) built
> it to the owner's backlog. State on 2026-12-24.

## Who is involved

| Stakeholder | Role | What they need | How they hear from the product |
| --- | --- | --- | --- |
| The owner | Product, decisions, accounts, money, legal; the first editor (`ADMIN_EMAIL`) | Findings worth reading, costs inside the limit | Admin page, editor alerts, GitHub Actions |
| Claude (Claude Code) | Builds code, tests and docs to the backlog; makes no price, legal or spending decisions; never sends email or creates accounts | Clear owner inputs | This repository |
| Editors | Review held-back findings, correct and withdraw | A short queue with reasons | Review screen, alerts |
| Readers (none yet) | Read the board and the daily email | Accurate, recent, sourced findings | Board, daily email |
| Regulators: RBI, MAS, SEBI, FCA | Their sites are linked or checked | Their terms kept | The permission requests ([drafts](../../docs/link-permission-requests.md)), not yet sent |
| Suppliers | Anthropic, Render, MongoDB Atlas, Resend, GitHub, Google, Razorpay | Their terms and limits kept | Dashboards and bills |
| A lawyer and a CA | Legal pages; GST and tax | Prepared questions | Not engaged yet ([payments.md](../../docs/payments.md), F9.4a) |

## RACI

R: does the work. A: accountable. C: consulted. I: informed.

| Activity | Owner | Claude | Editors | Lawyer or CA |
| --- | --- | --- | --- | --- |
| Backlog and priorities | A, R | C | – | – |
| Code, tests, docs | A | R | – | – |
| Keys, accounts, spending | A, R | – | – | – |
| Daily review of findings | A | – | R | – |
| Corrections and withdrawals | A | – | R | – |
| Prices, Pro scope, refunds | A, R | C | – | C |
| Legal pages, consent wording | A | R (drafts) | – | C |
| Release and rollback | A, R | C | – | – |

## How decisions are made and recorded

- **Decisions go into the backlog,** in `docs/backlog.xlsx` and mirrored in `plan/`. A finished task is marked
  done there.
- **The repository records the rest:** the README's "Changed from the travel radar" list, the docs, and commit
  messages.
- **There is no separate decision log.** [change-log.md](change-log.md) gathers the decisions that were revised.
