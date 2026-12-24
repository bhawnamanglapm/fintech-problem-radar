# Requirements traceability

Each requirement is a backlog task and its "done when" line ([backlog.md](backlog.md)). The tests named are the ones that
check it; open them for the exact cases. Results of the last run: [08-testing/results](../08-testing/results/README.md).

| REQ | Requirement (done when) | Verified by | Status |
| --- | --- | --- | --- |
| REQ-F1.2 | **Replace the travel text.** A search for travel wording finds it only in the categories (F2.1), the AI prompt (F3.1) and the sample data (F2.3) | [test_sweep_prompt](../../backend/tests/test_sweep_prompt.py), [test_seed](../../backend/tests/test_seed.py) | Done |
| REQ-F1.3 | **Create the fintech environment.** The fintech app runs on its own address with its own database and keys | **None** | Open (3) |
| REQ-F1.4 | **Run the app locally for real.** setup.cmd finishes on Windows, the backend starts, and one real sweep saves findings | **None** | Open (1) |
| REQ-F1.5 | **Move off Emergent.** Email sends through Resend and GitHub Actions runs the scheduled sweep, with no Emergent service or key | [test_emailer](../../backend/tests/test_emailer.py), [test_daily_schedule](../../backend/tests/test_daily_schedule.py) | Open (1) |
| REQ-F1.6 | **Replace Clerk with the app's own sign-in.** People sign up and sign in with an emailed link, Google or a password, and no Clerk code, package or key is left | [test_auth](../../backend/tests/test_auth.py), [e2e: subscriber](../../tests/e2e/test_journeys.py) | Done |
| REQ-F2.1 | **Switch to the fintech categories.** Only customer_pain, regulation, outage and industry are accepted and shown | [test_categories](../../backend/tests/test_categories.py) | Done |
| REQ-F2.2 | **Add the new finding fields.** A finding with all fields on the Finding fields tab saves, reloads and shows in the API | [test_finding_fields](../../backend/tests/test_finding_fields.py) | Done |
| REQ-F2.3 | **Create fintech sample data.** The demo board shows 12 fintech samples, each clearly marked as sample data | [test_seed](../../backend/tests/test_seed.py) | Done |
| REQ-F3.1 | **Write the fintech search prompt.** A test sweep returns valid items for every category without travel content | [test_sweep_prompt](../../backend/tests/test_sweep_prompt.py), test_claims_live (paid, not run) | Open (1) |
| REQ-F3.2 | **Sweep each category separately.** One run makes one search call per category, covering India, US, UK, EU and Singapore; if one category fails, the others still save | [test_sweep_categories](../../backend/tests/test_sweep_categories.py) | Done |
| REQ-F3.3 | **Add the source list.** Regulation findings link to an official regulator address on the list | [test_sources](../../backend/tests/test_sources.py) | Open (1) |
| REQ-F3.4 | **Improve duplicate removal.** The same story from two publishers creates one finding, not two | [test_dedupe](../../backend/tests/test_dedupe.py) | Done |
| REQ-F4.1 | **Check the source page.** No finding is published with a dead link or a publication date older than 14 days | [test_checks](../../backend/tests/test_checks.py) | Done |
| REQ-F4.2 | **Check claims against the source.** A made-up number or company in a test finding is caught | [test_claims](../../backend/tests/test_claims.py), test_claims_live (paid, not run) | Open (1) |
| REQ-F4.3 | **Flag sensitive items.** Fraud, breach, insolvency and misconduct claims about a named company never publish automatically | [test_publish](../../backend/tests/test_publish.py), [test_claims](../../backend/tests/test_claims.py) | Done |
| REQ-F4.4 | **Build a quality test set.** At least 95% of 50 checked findings match their source and every link opens | [test_quality](../../backend/tests/test_quality.py), [test_quality_set](../../backend/tests/test_quality_set.py) | Open (2) |
| REQ-F5.1 | **Show only published findings.** A pending or withdrawn finding appears nowhere public: list, detail, counts, trends or email | [test_public_status](../../backend/tests/test_public_status.py) | Done |
| REQ-F5.2 | **Build the review API.** Only an admin can change a status, and each change is recorded | [test_review](../../backend/tests/test_review.py) | Done |
| REQ-F5.3 | **Build the review screen.** The editor can clear a pending item without leaving the page, on a laptop or phone | [e2e: editor approves, edits and withdraws](../../tests/e2e/test_journeys.py) | Done |
| REQ-F5.4 | **Add public corrections.** A corrected finding shows what changed and when; readers can report an error | [test_review](../../backend/tests/test_review.py), [test_finding_fields](../../backend/tests/test_finding_fields.py) | Done |
| REQ-F6.1 | **Update the homepage.** A new visitor sees three real findings with sources and the last sweep time, with no pop-up | [test_public_status](../../backend/tests/test_public_status.py), [e2e: visitor](../../tests/e2e/test_journeys.py) | Done |
| REQ-F6.2 | **Open the findings list.** Anyone can browse published findings without an account or Pro plan | [test_open_board](../../backend/tests/test_open_board.py), [e2e: visitor](../../tests/e2e/test_journeys.py) | Done |
| REQ-F6.3 | **Update the finding page.** Every field on the Finding fields tab marked as shown to readers is visible | [test_finding_fields](../../backend/tests/test_finding_fields.py), [test_share](../../backend/tests/test_share.py), [e2e: visitor](../../tests/e2e/test_journeys.py) | Done |
| REQ-F6.4 | **Make pages accessible.** Main pages work at phone width, by keyboard and with a screen reader | manual axe-core check (docs/accessibility-check.md) | Open (1) |
| REQ-F7.1 | **Add the market filter.** Market and category work together, and the filtered page can be shared by link | [test_market_filter](../../backend/tests/test_market_filter.py), [e2e: visitor](../../tests/e2e/test_journeys.py) | Done |
| REQ-F7.2 | **Save market preferences.** A person's chosen markets and categories control their email | [test_market_prefs](../../backend/tests/test_market_prefs.py) | Done |
| REQ-F8.1 | **Rewrite the email.** The email holds 5 to 8 findings, each with a two-line problem, source and product idea | [test_daily_email](../../backend/tests/test_daily_email.py) | Open (1) |
| REQ-F8.2 | **Fix the sending schedule.** Each subscriber gets no more than one email per day, even if the job runs twice | [test_daily_schedule](../../backend/tests/test_daily_schedule.py) | Done |
| REQ-F8.3 | **Handle email failures.** A failed send is retried without sending twice | [test_email_failures](../../backend/tests/test_email_failures.py) | Done |
| REQ-F9.1 | **Add email consent.** Nobody gets the daily email until they tick an unticked box | [test_privacy](../../backend/tests/test_privacy.py), [e2e: subscriber](../../tests/e2e/test_journeys.py) | Done |
| REQ-F9.2 | **Simplify unsubscribe.** One click stops the email without signing in | [test_privacy](../../backend/tests/test_privacy.py), [e2e: subscriber](../../tests/e2e/test_journeys.py) | Done |
| REQ-F9.3 | **Add account deletion.** Deleting an account removes the person's data and sign-in records | [test_privacy](../../backend/tests/test_privacy.py), [e2e: subscriber](../../tests/e2e/test_journeys.py) | Done |
| REQ-F9.4 | **Add legal pages.** Privacy, terms and contact pages are linked in the footer and match what the app does | [test_site](../../backend/tests/test_site.py) | Open (1) |
| REQ-F10.1 | **Add the useful vote.** A person can vote once per finding and change the vote | [test_feedback](../../backend/tests/test_feedback.py) | Done |
| REQ-F10.2 | **Track key events.** Weekly active readers can be calculated from the events | [test_feedback](../../backend/tests/test_feedback.py) | Done |
| REQ-F10.3 | **Build the metrics view.** The admin page shows each metric with its definition | [test_feedback](../../backend/tests/test_feedback.py) | Done |
| REQ-F10.4 | **Set success targets.** Each metric in F10.3 has a written target, and the return rate that unlocks the paid plan is defined | **None** | Open (2) |
| REQ-F11.1 | **Add failure alerts.** A failed or empty sweep reaches the editor before the daily email goes out | [test_monitoring](../../backend/tests/test_monitoring.py) | Done |
| REQ-F11.2 | **Track cost.** The admin page shows cost per sweep, and sweeps stop at the spending limit | [test_monitoring](../../backend/tests/test_monitoring.py) | Done |
| REQ-F11.3 | **Protect public endpoints.** Repeated requests are limited and private data is not exposed | [test_security](../../backend/tests/test_security.py), [test_backup](../../backend/tests/test_backup.py) | Open (1) |
| REQ-F12.1 | **Write backend tests.** Tests cover the main rules and run without real AI or email calls | the whole backend suite, [test_rules](../../backend/tests/test_rules.py) | Done |
| REQ-F12.2 | **Write browser tests.** The main visitor, subscriber and editor journeys pass | tests/e2e | Done |
| REQ-F12.3 | **Automate checks.** A change cannot be merged when a test or build fails | .github/workflows/ci.yml | Done |
| REQ-F12.4 | **Release.** All release checks pass and the previous version can be restored | [e2e: editor withdraws (5-minute limit)](../../tests/e2e/test_journeys.py) | Open (4) |
| REQ-F12.5 | **Find beta readers.** A list of people who agreed to try the beta is ready before release | **None** | Open (2) |
| REQ-F13.1 | **Link related findings.** A finding shows earlier related problems and the markets they affected | [test_problems](../../backend/tests/test_problems.py), [e2e: problem history](../../tests/e2e/test_journeys.py) | Done |
| REQ-F13.2 | **Update the trends page.** Trends show repeated problems by market, not only counts | [test_problems](../../backend/tests/test_problems.py) | Done |
| REQ-F14.1 | **Export a PRD draft.** One click gives an editable draft with the source and assumptions marked | [test_prd](../../backend/tests/test_prd.py), [e2e: PRD draft](../../tests/e2e/test_journeys.py) | Done |
| REQ-F15.1 | **Save findings.** A signed-in person can save, list and remove findings | [test_saved](../../backend/tests/test_saved.py), [e2e: saves a finding](../../tests/e2e/test_journeys.py) | Done |
| REQ-F15.2 | **Add topic alerts.** A person gets an alert only for a matching, published finding | [test_alerts](../../backend/tests/test_alerts.py), [e2e: alert on and off](../../tests/e2e/test_journeys.py) | Done |
| REQ-F16.1 | **Turn on payments.** A test user can pay, gain access, cancel and keep access as promised | [test_billing](../../backend/tests/test_billing.py) | Open (1) |
| REQ-F17.1 | **Write the fintech case study.** A pm/ folder covers discovery, product definition, planning, launch, metrics and testing, in the travel case study's structure | **None** | Done |

## Gaps in coverage

- **REQ-F1.3 Create the fintech environment:** no automated test; owner or deployment step.
- **REQ-F1.4 Run the app locally for real:** no automated test; owner or deployment step.
- **REQ-F6.4 Make pages accessible:** see manual axe-core check (docs/accessibility-check.md).
- **REQ-F10.4 Set success targets:** no automated test; owner or deployment step.
- **REQ-F12.5 Find beta readers:** no automated test; owner or deployment step.
- **REQ-F17.1 Write the fintech case study:** a writing task; its links were checked by script on 2026-12-24 (61 files, none broken).

- **F12.3** names CI, but "cannot be merged" also needs branch protection on GitHub, an owner step ([release.md](../../docs/release.md)).
- **Paid tests** (`test_claims_live`) never run in CI and have not been run; they need an AI key and a spending limit (F4.2d).
