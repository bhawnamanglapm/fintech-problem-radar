# Stage 8 · Testing: the test plan

> **Stage 8 of 8.** State on 2026-12-24. The app has not been online, so every result comes from a local computer or
> from CI. Anything that needs a live site, a real outside service, money or a person is marked **Not run**.

## Why this stage

The radar publishes claims about named companies. A wrong finding can harm a company and the radar's trust, so
testing has to show that checks, review and withdrawal work before anyone reads it.

## Scope

- **In scope:** the backend API and rules, the built site, the browser journeys, email building, billing (against
  a fake Razorpay), accessibility, security basics.
- **Out of scope until online:** the real Claude API, Resend, Google, Razorpay, and Render.

## Environments

| Environment | What runs there |
| --- | --- |
| Local (Windows) | The backend on port 8001 with a local MongoDB; the full suite; the journeys; smoke and timing by curl |
| CI (GitHub Actions) | Type check, lint, build; the backend suite against MongoDB 9.0; the journeys in Chrome ([release.md](../../docs/release.md)) |
| Staging, production | Not created yet (F1.3) |

## Who does what

| Role | Who |
| --- | --- |
| Writes and runs automated tests | Claude (Claude Code) |
| Manual checks: screen reader, email apps, browsers | Owner |
| User acceptance | Owner and beta readers |
| Release sign-off | Owner |

## Status of the 20 components

| ID | Component | Status | Checks | Not run or not done | Results |
| --- | --- | --- | --- | --- | --- |
| [TS01](TS01-requirements-validation.md) | Requirements validation | Done (offline) | 3 | 0 | [2026-12-24](results/TS01-requirements-validation-results-2026-12-24.md) |
| [TS02](TS02-acceptance-criteria.md) | Acceptance criteria | Partly met | 3 | 1 | [2026-12-24](results/TS02-acceptance-criteria-results-2026-12-24.md) |
| [TS03](TS03-test-scenarios.md) | Test scenarios | Done (offline) | 7 | 1 | [2026-12-24](results/TS03-test-scenarios-results-2026-12-24.md) |
| [TS04](TS04-test-cases.md) | Test cases | Done (offline) | 2 | 0 | [2026-12-24](results/TS04-test-cases-results-2026-12-24.md) |
| [TS05](TS05-test-data.md) | Test data | Done | 3 | 1 | [2026-12-24](results/TS05-test-data-results-2026-12-24.md) |
| [TS06](TS06-unit-testing.md) | Unit testing | Done | 1 | 0 | [2026-12-24](results/TS06-unit-testing-results-2026-12-24.md) |
| [TS07](TS07-integration-testing.md) | Integration testing | Partly done | 5 | 4 | [2026-12-24](results/TS07-integration-testing-results-2026-12-24.md) |
| [TS08](TS08-system-testing.md) | System testing | Partly done | 2 | 1 | [2026-12-24](results/TS08-system-testing-results-2026-12-24.md) |
| [TS09](TS09-functional-testing.md) | Functional testing | Done (offline) | 3 | 1 | [2026-12-24](results/TS09-functional-testing-results-2026-12-24.md) |
| [TS10](TS10-ui-ux-testing.md) | UI and UX testing | Partly done | 2 | 1 | [2026-12-24](results/TS10-ui-ux-testing-results-2026-12-24.md) |
| [TS11](TS11-api-testing.md) | API testing | Done (offline) | 4 | 0 | [2026-12-24](results/TS11-api-testing-results-2026-12-24.md) |
| [TS12](TS12-regression-testing.md) | Regression testing | Done | 2 | 1 | [2026-12-24](results/TS12-regression-testing-results-2026-12-24.md) |
| [TS13](TS13-smoke-testing.md) | Smoke testing | Done locally | 5 | 0 | [2026-12-24](results/TS13-smoke-testing-results-2026-12-24.md) |
| [TS14](TS14-performance-testing.md) | Performance testing | Partly done | 6 | 1 | [2026-12-24](results/TS14-performance-testing-results-2026-12-24.md) |
| [TS15](TS15-security-testing.md) | Security testing | Partly done | 4 | 0 | [2026-12-24](results/TS15-security-testing-results-2026-12-24.md) |
| [TS16](TS16-user-acceptance-testing.md) | User acceptance testing | Not started | 2 | 2 | [2026-12-24](results/TS16-user-acceptance-testing-results-2026-12-24.md) |
| [TS17](TS17-accessibility-testing.md) | Accessibility testing | Partly done | 2 | 1 | [2026-12-24](results/TS17-accessibility-testing-results-2026-12-24.md) |
| [TS18](TS18-cross-browser-and-device-testing.md) | Cross-browser and device testing | Partly done | 3 | 2 | [2026-12-24](results/TS18-cross-browser-and-device-testing-results-2026-12-24.md) |
| [TS19](TS19-bug-reporting-and-retesting.md) | Bug reporting and retesting | Ongoing | 3 | 0 | [2026-12-24](results/TS19-bug-reporting-and-retesting-results-2026-12-24.md) |
| [TS20](TS20-production-validation.md) | Production validation | Not started | 4 | 3 | [2026-12-24](results/TS20-production-validation-results-2026-12-24.md) |
| | **Total** | | **66** | **20** | |

## Order of work

1. Offline first (done): TS01 to TS06, TS09, TS11, TS12, and the local parts of TS13 to TS15 and TS17.
2. After going online: TS07 and TS08 with real services, TS13 and TS14 on Render, TS20.
3. With people: TS10, TS16, TS17's screen-reader pass, TS18.

## Release entry and exit

- **Entry:** CI passes on `main`.
- **Exit (beta):** every check in the [launch plan](../05-business-case-and-launch/launch-plan.md) passes, no S1 or S2 bug is open, and
  the owner signs off (UAT-2).

## Bug severity

| Level | Meaning |
| --- | --- |
| S1 | A false or sensitive claim is public, or personal data is exposed |
| S2 | A sweep, the email or sign-in fails |
| S3 | A page or feature is broken, with a way around it |
| S4 | Wording, layout |

## Rules

- **No real money, email or AI in tests.** Tests block any request that leaves the computer; paid tests run only
  when asked ([backend/tests/README.md](../../backend/tests/README.md)).
- **Every bug fix comes with a test** that would catch it again.
- **Tests clean up** the records they make.

## The tasks

One file per component: what it means here, what is in place, gaps, and when it is done. TS01 to TS20 above.
