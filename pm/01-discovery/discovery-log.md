# Discovery log

Every fact here names the file it comes from. **No user research has been done for this product:** no interviews,
surveys or usage data. The sections below separate what is known from what is only assumed.

## Problem framing

**The job.** A product manager or founder in fintech wants to know, each day, which problems customers, regulators
and the industry are running into, so they can spot problems worth building for. In this product, "problems" means
outages, complaints, new rules, scams and industry trouble.

**Why it is hard.** These signals are spread across many places:
- news sites;
- the regulators' own pages (15 bodies in five markets: [official-sources.md](../../docs/official-sources.md));
- complaint databases;
- outage reports.

No one source covers India, the US, the UK, the EU and Singapore together (see [alternatives.md](alternatives.md)).

**The product's answer** ([README](../../README.md)):
- **A daily sweep.** Claude with web search looks for recent problems in four categories (customer pain,
  regulation, outages and app failures, and industry) across five markets.
- **Checks.** Each finding is checked against its source.
- **Editor review.** Anything sensitive waits for an editor.
- **Output.** Every finding becomes a short entry with a source link and a product idea, on a board and in one daily
  email.

**Where it came from.** It is a copy of the owner's Travel Problem Radar, moved to fintech. The code was imported on
2026-12-23 (commit `b8cf8c0`). The fintech backlog
([docs/backlog.xlsx](../../docs/backlog.xlsx), mirrored in [plan/](../../plan/)) was written the same day.

## Assumptions and their evidence

| ID | Assumption | Evidence so far | Status |
| --- | --- | --- | --- |
| DSC-01 | Fintech PMs and founders want a daily list of real problems, with sources | None from users. The owner's choice, carried over from the travel radar | **Untested** |
| DSC-02 | A model with web search finds recent, relevant fintech problems across five markets | The sweep is built and tested offline. **No real sweep has run** (F1.4c, F3.1e) | **Untested** |
| DSC-03 | An AI claim check, plus an editor for sensitive claims, stops most wrong findings before they are public | Built (F4, F5). The 50-finding test set that measures it is not labelled yet (F4.4a) | **Untested**; the target is 95% published accuracy ([quality-test-set.md](../../docs/quality-test-set.md)) |
| DSC-04 | Linking to regulators' own pages makes regulation findings more trustworthy | 15 official sources listed. RBI and MAS ask for permission before their inner pages are linked; the FCA's terms forbid bots ([link-permission-requests.md](../../docs/link-permission-requests.md)) | Partly blocked by permissions (F3.3e) |
| DSC-05 | One email a day is enough; more would be noise | Owner's choice (F8) | **Untested** |
| DSC-06 | Readers will turn a finding into product work, so a PRD draft helps | Built (F14). Use is counted by the `prd_exported` event ([metrics.md](../../docs/metrics.md)) | **Untested** |
| DSC-07 | People will pay once they return regularly | The backlog's F16 goal says "Charge only after people return regularly". The return rate that counts is not set (F10.4b) | **Untested**; owner input needed |

## What building taught

These are lessons from the build, recorded in the backlog, docs and commits. None of them comes from users.

- **Regulators restrict automated access.**
  - RBI and MAS ask for permission before their inner pages are linked.
  - The FCA's terms forbid bots, so the source check never opens the FCA's site.
  - This shaped the source rules (F3.3) and produced permission requests that are still to send
    ([link-permission-requests.md](../../docs/link-permission-requests.md)).
- **Wrong claims about named companies are the main harm.**
  - A finding that says a company committed fraud, had a breach, is insolvent or misbehaved never publishes on its
    own (F4.3). A word list and the claim-check AI both flag it.
  - Public corrections (F5.4) and a 5-minute withdraw path (F12.4b, measured at 3.3 seconds scripted:
    [release.md](../../docs/release.md)) followed from the same risk.
- **Consent shapes email.** The daily email is off until the person ticks an unticked box, and each choice is
  recorded (F9.1). The F15 alerts therefore ride inside the daily email rather than sending their own.
- **A bug can hide in untested code.** Billing had no tests until F16. `/billing/verify` had been broken since F1.6
  by a duplicate model name. It was found and fixed in F13 (commit `76df90e`), and a guard test now catches
  duplicate model names.

## Research gaps

- No interviews, surveys or usability tests.
- No real sweep yet, so the quality of findings is unknown (F1.4c, F3.1e, F4.4a).
- No usage data: the app is not online (F1.3).
- No head-to-head test against the alternatives: [alternatives.md](alternatives.md) compares published descriptions
  only.

## Interview plan (proposed, not done)

**Who to talk to.** The kinds of people listed in [beta-readers.md](../../docs/beta-readers.md):
- fintech PMs and founders;
- people in payments, lending or compliance teams;
- analysts or students who follow fintech in the five markets.

Who to invite is the owner's decision (F12.5a).

| # | Question | Tests |
| --- | --- | --- |
| 1 | How do you find out about outages, complaints and rule changes in your market today? | DSC-01, [alternatives](alternatives.md) |
| 2 | When did a problem you read about last turn into product work? What happened? | DSC-06 |
| 3 | Show three findings: which would you act on, and why? | DSC-02, DSC-03 |
| 4 | Would you trust a finding more with a regulator's link than a news link? | DSC-04 |
| 5 | How often would you want this: daily, weekly, only alerts? | DSC-05 |
| 6 | What would make it worth paying for, and how much is it worth to you? | DSC-07 |

The beta (F12.4d, F12.5) is the natural place to run it. Results would go into this log with dates.
