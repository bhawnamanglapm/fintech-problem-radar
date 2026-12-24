# Backlog by epic

Generated on 2026-12-24 from [plan/](../../plan/), which mirrors [docs/backlog.xlsx](../../docs/backlog.xlsx). Each feature
(F1 to F17) is an epic (`EP-`); each task is a requirement (`REQ-` plus the task ID). Change the spreadsheet, not this page.

## Epics

| Epic | Goal | Priority | Subtasks done | Open |
| --- | --- | --- | --- | --- |
| [EP-1 Project setup](../../plan/F01-project-setup.md) | Run the fintech app as its own project, separate from the travel radar | Must | 19 | 5 |
| [EP-2 Finding data model](../../plan/F02-finding-data-model.md) | Store everything a PM needs to trust and act on a finding | Must | 10 | 0 |
| [EP-3 Sweep engine](../../plan/F03-sweep-engine.md) | Find recent, sourced fintech problems in five markets | Must | 15 | 2 |
| [EP-4 AI quality checks](../../plan/F04-ai-quality-checks.md) | Stop weak, old or unsupported findings before anyone sees them | Must | 12 | 3 |
| [EP-5 Editor review](../../plan/F05-editor-review.md) | Let the editor approve, edit or withdraw any finding | Must | 13 | 0 |
| [EP-6 Public pages](../../plan/F06-public-pages.md) | Show the value before asking anyone to sign up | Must | 14 | 1 |
| [EP-7 Filters and preferences](../../plan/F07-filters-and-preferences.md) | Let people see only the markets and problems they care about | Must | 6 | 0 |
| [EP-8 Daily email](../../plan/F08-daily-email.md) | Send one short, useful email a day | Must | 10 | 1 |
| [EP-9 Accounts and privacy](../../plan/F09-accounts-and-privacy.md) | Collect little data, with clear consent and easy exit | Must | 11 | 1 |
| [EP-10 Feedback and analytics](../../plan/F10-feedback-and-analytics.md) | Learn whether findings are useful and people return | Must | 9 | 2 |
| [EP-11 Monitoring and security](../../plan/F11-monitoring-and-security.md) | Know quickly when something breaks | Must | 8 | 1 |
| [EP-12 Testing and release](../../plan/F12-testing-and-release.md) | Release safely | Must | 8 | 6 |
| [EP-13 Problem history](../../plan/F13-problem-history.md) | Show when the same problem keeps appearing | Later | 5 | 0 |
| [EP-14 PRD export](../../plan/F14-prd-export.md) | Turn a finding into a starting PRD | Later | 3 | 0 |
| [EP-15 Saved findings and alerts](../../plan/F15-saved-findings-and-alerts.md) | Give returning readers more control | Later | 5 | 0 |
| [EP-16 Paid plan](../../plan/F16-paid-plan.md) | Charge only after people return regularly | Later | 3 | 1 |
| [EP-17 Case study](../../plan/F17-case-study.md) | Show the product thinking behind the radar, as for the travel radar | Later | 0 | 4 |
| **Total** | | | **151** | **27** |

## Open subtasks

Every subtask still open on 2026-12-24, and why. "Owner" means it needs a decision, an account,
a key, money or a person, so it was left for the owner under the build rules.

| Subtask | What | Area | Status |
| --- | --- | --- | --- |
| F1.3a | Create the fintech deployment and its own database (DB_NAME) | DevOps | In progress |
| F1.3b | Set keys for AI, Resend, Google sign-in and the scheduled job; keep them out of the repo | DevOps | In progress |
| F1.3d | Connect the web address (onrender.com for now; a custom domain later) | DevOps | In progress |
| F1.4c | Set a spending limit in Claude Console, then run one real sweep through /api/cron/sweep and check the findings saved | AI | To do |
| F1.5e | Verify a sending domain in Resend once the app has its own domain (with F1.3d), then set EMAIL_FROM to an address on it, so email reaches everyone and not only your Resend account | DevOps | To do |
| F3.1e | Run one paid test sweep once ANTHROPIC_API_KEY and a spending limit are set; check every category comes back with markets and nothing about travel | AI | To do |
| F3.3e | Send the link-permission requests to RBI and MAS, the notice to SEBI and the automated-check consent request to the FCA (drafts in docs/link-permission-requests.md); when RBI or MAS agree, set its linking to allowed in sources.py, and when the FCA agrees, set its automated to allowed. Also read NPCI's and FATF's terms in a browser | Content | To do |
| F4.2d | Run the live claim test once ANTHROPIC_API_KEY and a spending limit are set: RUN_PAID_TESTS=1 pytest tests/test_claims_live.py (4 Haiku calls) must catch the made-up number and company, and flag a misconduct claim as sensitive | QA | To do |
| F4.4a | Collect and hand-label 50 findings across markets and categories (export with quality/export_set.py; label in quality/set.csv) | QA | To do |
| F4.4d | Compare Haiku and Sonnet on the set and use the cheapest model that passes | AI | To do |
| F6.4c | Run an automated accessibility check and one manual screen-reader pass | QA | To do |
| F8.1e | Check the email in Gmail and Outlook, on phone and desktop | QA | To do |
| F9.4a | Write privacy, terms and contact pages, then get them legally reviewed | Content | To do |
| F10.4a | Write a target for each metric in F10.3 | Content | To do |
| F10.4b | Define the return rate that counts as people returning regularly, for F16 | Content | To do |
| F11.3d | Set up database backups and test one restore | DevOps | To do |
| F12.4a | Run three scheduled sweeps in a row with no unnoticed failure | QA | To do |
| F12.4c | Write and test the steps to restore the previous version | DevOps | To do |
| F12.4d | Release to beta users first | DevOps | To do |
| F12.4e | Update the README's current state once F1 to F3 are done | Content | To do |
| F12.5a | Decide who the first readers are and where to reach them | Content | To do |
| F12.5b | Invite them and keep a list of who agreed | Content | To do |
| F16.1a | Decide the price, currency and what Pro includes | Content | To do |
| F17.1a | Copy the travel case study's pm/ folder structure, without its travel content | Content | To do |
| F17.1b | Write discovery and product definition: problem, users, PRD and KPIs | Content | To do |
| F17.1c | Write the roadmap, business case and launch notes from this backlog | Content | To do |
| F17.1d | Record the release test results | QA | To do |

## Tasks

| Task | Done when | Subtasks open |
| --- | --- | --- |
| [F1.2 Replace the travel text](../../plan/F01-project-setup/F1.2-replace-the-travel-text/README.md) | A search for travel wording finds it only in the categories (F2.1), the AI prompt (F3.1) and the sample data (F2.3) | – |
| [F1.3 Create the fintech environment](../../plan/F01-project-setup/F1.3-create-the-fintech-environment/README.md) | The fintech app runs on its own address with its own database and keys | 3 |
| [F1.4 Run the app locally for real](../../plan/F01-project-setup/F1.4-run-the-app-locally-for-real/README.md) | setup.cmd finishes on Windows, the backend starts, and one real sweep saves findings | 1 |
| [F1.5 Move off Emergent](../../plan/F01-project-setup/F1.5-move-off-emergent/README.md) | Email sends through Resend and GitHub Actions runs the scheduled sweep, with no Emergent service or key | 1 |
| [F1.6 Replace Clerk with the app's own sign-in](../../plan/F01-project-setup/F1.6-replace-clerk-with-the-app-s-own-sign-in/README.md) | People sign up and sign in with an emailed link, Google or a password, and no Clerk code, package or key is left | – |
| [F2.1 Switch to the fintech categories](../../plan/F02-finding-data-model/F2.1-switch-to-the-fintech-categories/README.md) | Only customer_pain, regulation, outage and industry are accepted and shown | – |
| [F2.2 Add the new finding fields](../../plan/F02-finding-data-model/F2.2-add-the-new-finding-fields/README.md) | A finding with all fields on the Finding fields tab saves, reloads and shows in the API | – |
| [F2.3 Create fintech sample data](../../plan/F02-finding-data-model/F2.3-create-fintech-sample-data/README.md) | The demo board shows 12 fintech samples, each clearly marked as sample data | – |
| [F3.1 Write the fintech search prompt](../../plan/F03-sweep-engine/F3.1-write-the-fintech-search-prompt/README.md) | A test sweep returns valid items for every category without travel content | 1 |
| [F3.2 Sweep each category separately](../../plan/F03-sweep-engine/F3.2-sweep-each-category-separately/README.md) | One run makes one search call per category, covering India, US, UK, EU and Singapore; if one category fails, the others still save | – |
| [F3.3 Add the source list](../../plan/F03-sweep-engine/F3.3-add-the-source-list/README.md) | Regulation findings link to an official regulator address on the list | 1 |
| [F3.4 Improve duplicate removal](../../plan/F03-sweep-engine/F3.4-improve-duplicate-removal/README.md) | The same story from two publishers creates one finding, not two | – |
| [F4.1 Check the source page](../../plan/F04-ai-quality-checks/F4.1-check-the-source-page/README.md) | No finding is published with a dead link or a publication date older than 14 days | – |
| [F4.2 Check claims against the source](../../plan/F04-ai-quality-checks/F4.2-check-claims-against-the-source/README.md) | A made-up number or company in a test finding is caught | 1 |
| [F4.3 Flag sensitive items](../../plan/F04-ai-quality-checks/F4.3-flag-sensitive-items/README.md) | Fraud, breach, insolvency and misconduct claims about a named company never publish automatically | – |
| [F4.4 Build a quality test set](../../plan/F04-ai-quality-checks/F4.4-build-a-quality-test-set/README.md) | At least 95% of 50 checked findings match their source and every link opens | 2 |
| [F5.1 Show only published findings](../../plan/F05-editor-review/F5.1-show-only-published-findings/README.md) | A pending or withdrawn finding appears nowhere public: list, detail, counts, trends or email | – |
| [F5.2 Build the review API](../../plan/F05-editor-review/F5.2-build-the-review-api/README.md) | Only an admin can change a status, and each change is recorded | – |
| [F5.3 Build the review screen](../../plan/F05-editor-review/F5.3-build-the-review-screen/README.md) | The editor can clear a pending item without leaving the page, on a laptop or phone | – |
| [F5.4 Add public corrections](../../plan/F05-editor-review/F5.4-add-public-corrections/README.md) | A corrected finding shows what changed and when; readers can report an error | – |
| [F6.1 Update the homepage](../../plan/F06-public-pages/F6.1-update-the-homepage/README.md) | A new visitor sees three real findings with sources and the last sweep time, with no pop-up | – |
| [F6.2 Open the findings list](../../plan/F06-public-pages/F6.2-open-the-findings-list/README.md) | Anyone can browse published findings without an account or Pro plan | – |
| [F6.3 Update the finding page](../../plan/F06-public-pages/F6.3-update-the-finding-page/README.md) | Every field on the Finding fields tab marked as shown to readers is visible | – |
| [F6.4 Make pages accessible](../../plan/F06-public-pages/F6.4-make-pages-accessible/README.md) | Main pages work at phone width, by keyboard and with a screen reader | 1 |
| [F7.1 Add the market filter](../../plan/F07-filters-and-preferences/F7.1-add-the-market-filter/README.md) | Market and category work together, and the filtered page can be shared by link | – |
| [F7.2 Save market preferences](../../plan/F07-filters-and-preferences/F7.2-save-market-preferences/README.md) | A person's chosen markets and categories control their email | – |
| [F8.1 Rewrite the email](../../plan/F08-daily-email/F8.1-rewrite-the-email/README.md) | The email holds 5 to 8 findings, each with a two-line problem, source and product idea | 1 |
| [F8.2 Fix the sending schedule](../../plan/F08-daily-email/F8.2-fix-the-sending-schedule/README.md) | Each subscriber gets no more than one email per day, even if the job runs twice | – |
| [F8.3 Handle email failures](../../plan/F08-daily-email/F8.3-handle-email-failures/README.md) | A failed send is retried without sending twice | – |
| [F9.1 Add email consent](../../plan/F09-accounts-and-privacy/F9.1-add-email-consent/README.md) | Nobody gets the daily email until they tick an unticked box | – |
| [F9.2 Simplify unsubscribe](../../plan/F09-accounts-and-privacy/F9.2-simplify-unsubscribe/README.md) | One click stops the email without signing in | – |
| [F9.3 Add account deletion](../../plan/F09-accounts-and-privacy/F9.3-add-account-deletion/README.md) | Deleting an account removes the person's data and sign-in records | – |
| [F9.4 Add legal pages](../../plan/F09-accounts-and-privacy/F9.4-add-legal-pages/README.md) | Privacy, terms and contact pages are linked in the footer and match what the app does | 1 |
| [F10.1 Add the useful vote](../../plan/F10-feedback-and-analytics/F10.1-add-the-useful-vote/README.md) | A person can vote once per finding and change the vote | – |
| [F10.2 Track key events](../../plan/F10-feedback-and-analytics/F10.2-track-key-events/README.md) | Weekly active readers can be calculated from the events | – |
| [F10.3 Build the metrics view](../../plan/F10-feedback-and-analytics/F10.3-build-the-metrics-view/README.md) | The admin page shows each metric with its definition | – |
| [F10.4 Set success targets](../../plan/F10-feedback-and-analytics/F10.4-set-success-targets/README.md) | Each metric in F10.3 has a written target, and the return rate that unlocks the paid plan is defined | 2 |
| [F11.1 Add failure alerts](../../plan/F11-monitoring-and-security/F11.1-add-failure-alerts/README.md) | A failed or empty sweep reaches the editor before the daily email goes out | – |
| [F11.2 Track cost](../../plan/F11-monitoring-and-security/F11.2-track-cost/README.md) | The admin page shows cost per sweep, and sweeps stop at the spending limit | – |
| [F11.3 Protect public endpoints](../../plan/F11-monitoring-and-security/F11.3-protect-public-endpoints/README.md) | Repeated requests are limited and private data is not exposed | 1 |
| [F12.1 Write backend tests](../../plan/F12-testing-and-release/F12.1-write-backend-tests/README.md) | Tests cover the main rules and run without real AI or email calls | – |
| [F12.2 Write browser tests](../../plan/F12-testing-and-release/F12.2-write-browser-tests/README.md) | The main visitor, subscriber and editor journeys pass | – |
| [F12.3 Automate checks](../../plan/F12-testing-and-release/F12.3-automate-checks/README.md) | A change cannot be merged when a test or build fails | – |
| [F12.4 Release](../../plan/F12-testing-and-release/F12.4-release/README.md) | All release checks pass and the previous version can be restored | 4 |
| [F12.5 Find beta readers](../../plan/F12-testing-and-release/F12.5-find-beta-readers/README.md) | A list of people who agreed to try the beta is ready before release | 2 |
| [F13.1 Link related findings](../../plan/F13-problem-history/F13.1-link-related-findings/README.md) | A finding shows earlier related problems and the markets they affected | – |
| [F13.2 Update the trends page](../../plan/F13-problem-history/F13.2-update-the-trends-page/README.md) | Trends show repeated problems by market, not only counts | – |
| [F14.1 Export a PRD draft](../../plan/F14-prd-export/F14.1-export-a-prd-draft/README.md) | One click gives an editable draft with the source and assumptions marked | – |
| [F15.1 Save findings](../../plan/F15-saved-findings-and-alerts/F15.1-save-findings/README.md) | A signed-in person can save, list and remove findings | – |
| [F15.2 Add topic alerts](../../plan/F15-saved-findings-and-alerts/F15.2-add-topic-alerts/README.md) | A person gets an alert only for a matching, published finding | – |
| [F16.1 Turn on payments](../../plan/F16-paid-plan/F16.1-turn-on-payments/README.md) | A test user can pay, gain access, cancel and keep access as promised | 1 |
| [F17.1 Write the fintech case study](../../plan/F17-case-study/F17.1-write-the-fintech-case-study/README.md) | A pm/ folder covers discovery, product definition, planning, launch, metrics and testing, in the travel case study's structure | 4 |
