# Fintech Problem Radar PRD, v1

The product as built on 2026-12-24. Requirements are the backlog's tasks, each with its "done when" line
([traceability.md](traceability.md)). Facts link to their source. Anything not decided is in **Open questions**.

## Summary

Fintech Problem Radar finds recent, sourced fintech problems worldwide and turns each one into a product idea
([README](../../README.md)).

**How it works:**
- **The sweep.** Once a day it searches four categories across five markets: India, the US, the UK, the EU and
  Singapore.
- **The checks.** Every new finding is checked against its source page. Anything held back, including any sensitive
  claim about a named company, waits for an editor.
- **The output.** Readers see published findings on a board and get one email a day.

**Status:** built and tested on a local computer. It is not online yet, and no real sweep has run.

## Users

| User | Need | Source |
| --- | --- | --- |
| Reader: a fintech PM or founder | Problems worth building for, with sources, in the markets they work in | [beta-readers.md](../../docs/beta-readers.md) |
| Reader: payments, lending or compliance staff | To follow outages, complaints and rule changes | [beta-readers.md](../../docs/beta-readers.md) |
| Reader: analyst or student | To follow fintech in the five markets | [beta-readers.md](../../docs/beta-readers.md) |
| Editor (admin) | To review held-back findings, correct or withdraw anything wrong, and watch cost and failures | F5, F11 |

These kinds of user are the owner's assumptions. None has been interviewed ([discovery-log.md](../01-discovery/discovery-log.md)).

## Goals

| Goal | From the backlog |
| --- | --- |
| G1 Trust: no weak, old or unsupported finding goes public | EP-4 "Stop weak, old or unsupported findings before anyone sees them" |
| G2 Control: an editor can approve, edit or withdraw anything | EP-5 |
| G3 Value first: show real findings before asking anyone to sign up | EP-6 |
| G4 Relevance: people see only the markets and problems they care about | EP-7 |
| G5 One useful email a day | EP-8 |
| G6 Privacy: little data, clear consent, easy exit | EP-9 |
| G7 Learning: know whether findings are useful and people return | EP-10 |
| G8 Reliability: know quickly when something breaks; release safely | EP-11, EP-12 |
| G9 Revenue: charge only after people return regularly | EP-16 |

Measures for each goal: [kpis.md](kpis.md).

## Plans

| | Free | Pro |
| --- | --- | --- |
| Price | ₹0 | ₹1 a month or ₹1 a year: test prices until the owner sets real ones (F16.1a, [payments.md](../../docs/payments.md)) |
| Daily email (markets and categories chosen) | Yes | Yes |
| Board, finding pages, full trends | Yes, while `PRO_GATE` is off (the default, F6.2a) | Yes |
| Saved findings, alerts on saved views | Listed as Pro when the gate is on (F15) | Yes |

**While the gate is off,** everything is open and nothing is charged. Turning the gate on is the owner's decision
(EP-16).

## Requirements

All 52 tasks, F1.2 to F17.1, are listed with their "done when" lines, tests and status in
[traceability.md](traceability.md). The groups:

| Group | Requirements | What they add |
| --- | --- | --- |
| Setup | REQ-F1.2 to F1.6 | Its own project: fintech text, Resend email, GitHub Actions schedule, its own sign-in |
| Findings | REQ-F2.1 to F2.3 | Four fintech categories; fields for market, confidence, key date, buyer, existing solutions and review status; 12 samples |
| Sweep | REQ-F3.1 to F3.4 | One search per category across five markets; official sources for regulation; duplicate removal by meaning |
| Quality | REQ-F4.1 to F4.4 | A source-page check, a claim check, sensitive-claim flags, and a quality test set |
| Review | REQ-F5.1 to F5.4 | Only published findings are public; review API and screen; public corrections |
| Pages | REQ-F6.1 to F6.4, F7.1 to F7.2 | Homepage, open board, finding page, accessibility, market filter and preferences |
| Email | REQ-F8.1 to F8.3 | Up to 8 findings, once a day, retries without duplicates |
| Privacy | REQ-F9.1 to F9.4 | Consent, one-click unsubscribe, account deletion, legal pages |
| Learning | REQ-F10.1 to F10.4 | Useful votes, events, metrics view, targets |
| Operations | REQ-F11.1 to F11.3, F12.1 to F12.5 | Alerts, cost limit, request limits, tests, CI, release |
| Later | REQ-F13 to F16 | Problem history, PRD export, saved findings and alerts, the paid plan |

## Non-functional requirements

| Area | Requirement | Source |
| --- | --- | --- |
| Cost | Visitors never start an AI call. Sweeps stop at `MONTHLY_AI_LIMIT_USD` ($30 by default, a starting value, not a measured cost) | [operations.md](../../docs/operations.md) |
| Freshness | No published finding has a dead link or a publication date older than 14 days | REQ-F4.1 |
| Response to harm | A wrong finding can be withdrawn within 5 minutes; a scripted run took 3.3 seconds | [release.md](../../docs/release.md) |
| Accessibility | WCAG 2.1 AA by axe-core on the main pages, with no problems found; fits a 360-pixel screen; screen-reader pass still to do | [accessibility-check.md](../../docs/accessibility-check.md) |
| Privacy | No tracking images or links in email. Events only with consent, deleted after about 13 months | [metrics.md](../../docs/metrics.md) |
| Safety of tests | Tests never reach the AI, email or any other site | [backend/tests/README.md](../../backend/tests/README.md) |
| Security | Request limits on sign-in, search, votes and unsubscribe; the editor's fields never reach public pages | REQ-F11.3, REQ-F2.2 |

## Non-goals

- **No investment advice, price news or promotion** in findings. This is in the sweep's prompt (README,
  "Changed from the travel radar").
- **No email opens or clicks are measured** ([metrics.md](../../docs/metrics.md)).
- **No separate alert emails.** Alerts ride in the one daily email (F15.2).
- **No AI in the PRD draft.** It is built only from the finding's saved fields (F14.1).

## Open questions

| # | Question | Owner input |
| --- | --- | --- |
| 1 | Does a real sweep find good findings in all five markets? | Run F1.4c and F3.1e (paid) |
| 2 | Which claim-check model is cheapest at 95% published accuracy? | Label 50 findings (F4.4a), then score (F4.4d) |
| 3 | What are the targets for each metric, and what return rate unlocks payment? | F10.4a, F10.4b |
| 4 | Price, currency and what Pro includes | F16.1a |
| 5 | Are the privacy and terms pages right in law, and does the consent wording cover alerts? | Legal review (F9.4a) |
| 6 | Will RBI and MAS allow links to their inner pages, and the FCA automated checks? | Send the requests (F3.3e) |
