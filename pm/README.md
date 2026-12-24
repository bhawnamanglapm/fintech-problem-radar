# Fintech Problem Radar: the product management case study

> **Built and tested, not yet live.** One product owner, Bhawna Mangla, set the backlog. Claude (Claude Code) built
> it on 2026-12-23 and 2026-12-24. Each figure here names its source. Where no source exists, the gap is marked
> **OWNER INPUT NEEDED** or **Not measured**. No figures were made up to fill the template.

This folder presents the project as a product manager would, in the same eight stages as the owner's Travel Problem
Radar case study:
1. discovery;
2. product definition;
3. design;
4. planning and governance;
5. business case and launch;
6. executive communication;
7. data and metrics;
8. testing.

The engineering facts live in [`docs/`](../docs/), the [README](../README.md) and the backlog
([`docs/backlog.xlsx`](../docs/backlog.xlsx), mirrored in [`plan/`](../plan/)). These pages summarise them and link
back.

## At a glance

| | |
| --- | --- |
| **Role** | Product owner. Built with Claude Code |
| **Domain** | Fintech: customer pain, regulation, outages and app failures, and industry problems in India, the US, the UK, the EU and Singapore |
| **Timeline** | Code imported from the travel radar and backlog written on 2026-12-23 (`b8cf8c0`). Features F1 to F16 built by 2026-12-24 |
| **Status (2026-12-24)** | Built and tested on a local computer and in CI. Not online; no real sweep yet. 151 of 178 backlog subtasks done before this case study; the open ones need the owner: accounts, keys, money, decisions or people |
| **Build record** | 683 backend tests pass (7 skipped) and 6 browser journeys pass, in CI run 51552695683 on 2026-12-24. 109 commits on `main` before this case study, without one paid call |
| **Users** | **None.** No interviews, surveys or usage data |
| **Price** | Free while `PRO_GATE` is off. Pro is built with a ₹1 placeholder price. The real price is **OWNER INPUT NEEDED** (F16.1a) |

## The problem

Signals about fintech problems are spread across news sites, 15 regulators' own pages in five markets, complaint
databases and outage reports. No one source covers them all ([alternatives](01-discovery/alternatives.md)). A
product manager has no time to read them every day.

## The solution

**Each day** ([README](../README.md)):
1. **Search.** A sweep asks Claude, with web search, for recent problems in four categories across five markets.
2. **Check.** Each new finding's source page is opened, and a second, cheaper AI call checks the finding's claims
   against that page.
3. **Hold or publish.** Anything that fails, or makes a sensitive claim about a named company, waits for an editor.
4. **Deliver.** Readers see published findings on a board, with filters, problem history and PRD drafts, and get
   one email a day for the markets and categories they chose.

## How I approached it

| Stage | What it holds | Files |
| --- | --- | --- |
| 1. Discovery | Problem framing, untested assumptions, what building taught, gaps, an interview plan (not run), alternatives | [discovery-log.md](01-discovery/discovery-log.md), [alternatives.md](01-discovery/alternatives.md) |
| 2. Product definition | PRD v1, backlog by epic, requirement-to-test traceability, KPI catalogue | [prd.md](02-product-definition/prd.md), [backlog.md](02-product-definition/backlog.md), [traceability.md](02-product-definition/traceability.md), [kpis.md](02-product-definition/kpis.md) |
| 3. Design | Screens, who sees what, the daily journey, display rules, trade-offs | [flows-and-screens.md](03-design/flows-and-screens.md) |
| 4. Planning and governance | Roadmap, RAID log, revised decisions, stakeholders and RACI | [roadmap.md](04-planning-and-governance/roadmap.md), [raid-log.md](04-planning-and-governance/raid-log.md), [change-log.md](04-planning-and-governance/change-log.md), [stakeholders.md](04-planning-and-governance/stakeholders.md) |
| 5. Business case and launch | **Plans, not results:** cost floor, go-to-market with gates, launch checklist (4 of 18 pass), post-launch plan | [business-case.md](05-business-case-and-launch/business-case.md), [go-to-market.md](05-business-case-and-launch/go-to-market.md), [launch-plan.md](05-business-case-and-launch/launch-plan.md), [post-launch-plan.md](05-business-case-and-launch/post-launch-plan.md) |
| 6. Executive communication | One page ending in the owner's decisions | [executive-review.md](06-executive-communication/executive-review.md) |
| 7. Data and metrics | What is stored and for how long, how each KPI is computed, what isn't measured | [data-and-metrics.md](07-data-and-metrics/data-and-metrics.md) |
| 8. Testing | A test plan and 20 components. First run on 2026-12-24: 66 checks, 20 not run because they need a live site, a real service or a person; offline ready, release not ready to sign off | [README.md](08-testing/README.md), [results/](08-testing/results/README.md) |

The one-page summary is [CASE_STUDY.md](CASE_STUDY.md).

## Decisions worth discussing

> **OWNER INPUT NEEDED:** confirm these, or swap any of them for others from the
> [change log](04-planning-and-governance/change-log.md).

| # | Decision | Why | What it gave up | Source |
| --- | --- | --- | --- | --- |
| 1 | **An AI finds problems; a second AI call and an editor check them.** Sensitive claims about named companies never publish on their own | A wrong claim can harm a company; the source must back every number, date and company | Editor work every morning; held findings wait up to the next email | F4, F5, [README](../README.md) |
| 2 | **Link regulators' own pages, and respect their terms** | Official sources are more trustworthy | RBI and MAS findings link to news until they give permission; the FCA's site is never opened | F3.3, [link-permission-requests.md](../docs/link-permission-requests.md) |
| 3 | **Open board while free** (`PRO_GATE` off) | Show the value before asking anyone to sign up | Nothing to sell until the gate is turned on | CR-05 |
| 4 | **One email a day, with alerts inside it** | One consent, one limit and one unsubscribe cover everything | Readers can't get more; alerts wait for the morning | CR-07, F15.2 |
| 5 | **Charge only after people return regularly** | The backlog's goal for F16 | No revenue during the beta | EP-16, [payments.md](../docs/payments.md) |
| 6 | **Build everything without spending; list the paid steps for the owner** | Spending, accounts and keys are the owner's decisions | Quality and cost are untested on real data | [roadmap.md](04-planning-and-governance/roadmap.md) |

## Traceability IDs

| Prefix | Meaning | Defined in |
| --- | --- | --- |
| `DSC-` | Discovery assumption | [discovery-log.md](01-discovery/discovery-log.md) |
| `ALT-` | Alternative a user has today | [alternatives.md](01-discovery/alternatives.md) |
| `EP-` | Epic: a backlog feature, F1 to F17 | [backlog.md](02-product-definition/backlog.md) |
| `REQ-` | Requirement: a backlog task and its "done when" line | [traceability.md](02-product-definition/traceability.md) |
| `KPI-` | Measure of success | [kpis.md](02-product-definition/kpis.md) |
| `R-` `A-` `I-` `D-` | Risk, assumption, issue, dependency | [raid-log.md](04-planning-and-governance/raid-log.md) |
| `CR-` | Change request: a decision later revised | [change-log.md](04-planning-and-governance/change-log.md) |
| `RM-` | Roadmap item | [roadmap.md](04-planning-and-governance/roadmap.md) |
| `LR-` | Launch-readiness check | [launch-plan.md](05-business-case-and-launch/launch-plan.md) |
| `TS` | Testing component | [08-testing](08-testing/README.md) |

## Known gaps

- **No user research.** The interview plan is not run.
- **No real findings.** No sweep has run, so quality and cost are not measured.
- **No usage or revenue data.** The app is not online.
- **No release sign-off.** 20 of 66 test checks need a live site, a real service or a person.
- **No hands-on comparison with alternatives.** Published descriptions only.

## How this section was built

Written on 2026-12-24 with Claude Code, from this repository's documents, code, tests and git history. The local
smoke and timing checks were run that day. The alternatives were read from their own pages that day. The layout
follows the owner's Travel Problem Radar case study, without its travel content.
