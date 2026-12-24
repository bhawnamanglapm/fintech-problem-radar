# Test run results, 2026-12-24

| | |
|---|---|
| Code | `main` at `e470596` (F16 done), plus this case study |
| CI | Run 51552695683: 683 backend tests passed, 7 skipped; 6 browser journeys passed (35.5 s) |
| Local | The same suite (683 passed, 7 skipped) and journeys (6 passed); smoke and timing by curl against the built site |
| Not covered | Anything online: the app has never been deployed |

## Index

| Task | Results | Checks | Not run or not done |
| --- | --- | --- | --- |
| TS01 Requirements validation | [TS01-requirements-validation-results-2026-12-24.md](TS01-requirements-validation-results-2026-12-24.md) | 3 | 0 |
| TS02 Acceptance criteria | [TS02-acceptance-criteria-results-2026-12-24.md](TS02-acceptance-criteria-results-2026-12-24.md) | 3 | 1 |
| TS03 Test scenarios | [TS03-test-scenarios-results-2026-12-24.md](TS03-test-scenarios-results-2026-12-24.md) | 7 | 1 |
| TS04 Test cases | [TS04-test-cases-results-2026-12-24.md](TS04-test-cases-results-2026-12-24.md) | 2 | 0 |
| TS05 Test data | [TS05-test-data-results-2026-12-24.md](TS05-test-data-results-2026-12-24.md) | 3 | 1 |
| TS06 Unit testing | [TS06-unit-testing-results-2026-12-24.md](TS06-unit-testing-results-2026-12-24.md) | 1 | 0 |
| TS07 Integration testing | [TS07-integration-testing-results-2026-12-24.md](TS07-integration-testing-results-2026-12-24.md) | 5 | 4 |
| TS08 System testing | [TS08-system-testing-results-2026-12-24.md](TS08-system-testing-results-2026-12-24.md) | 2 | 1 |
| TS09 Functional testing | [TS09-functional-testing-results-2026-12-24.md](TS09-functional-testing-results-2026-12-24.md) | 3 | 1 |
| TS10 UI and UX testing | [TS10-ui-ux-testing-results-2026-12-24.md](TS10-ui-ux-testing-results-2026-12-24.md) | 2 | 1 |
| TS11 API testing | [TS11-api-testing-results-2026-12-24.md](TS11-api-testing-results-2026-12-24.md) | 4 | 0 |
| TS12 Regression testing | [TS12-regression-testing-results-2026-12-24.md](TS12-regression-testing-results-2026-12-24.md) | 2 | 1 |
| TS13 Smoke testing | [TS13-smoke-testing-results-2026-12-24.md](TS13-smoke-testing-results-2026-12-24.md) | 5 | 0 |
| TS14 Performance testing | [TS14-performance-testing-results-2026-12-24.md](TS14-performance-testing-results-2026-12-24.md) | 6 | 1 |
| TS15 Security testing | [TS15-security-testing-results-2026-12-24.md](TS15-security-testing-results-2026-12-24.md) | 4 | 0 |
| TS16 User acceptance testing | [TS16-user-acceptance-testing-results-2026-12-24.md](TS16-user-acceptance-testing-results-2026-12-24.md) | 2 | 2 |
| TS17 Accessibility testing | [TS17-accessibility-testing-results-2026-12-24.md](TS17-accessibility-testing-results-2026-12-24.md) | 2 | 1 |
| TS18 Cross-browser and device testing | [TS18-cross-browser-and-device-testing-results-2026-12-24.md](TS18-cross-browser-and-device-testing-results-2026-12-24.md) | 3 | 2 |
| TS19 Bug reporting and retesting | [TS19-bug-reporting-and-retesting-results-2026-12-24.md](TS19-bug-reporting-and-retesting-results-2026-12-24.md) | 3 | 0 |
| TS20 Production validation | [TS20-production-validation-results-2026-12-24.md](TS20-production-validation-results-2026-12-24.md) | 4 | 3 |
| **Total** | | **66** | **20** |

## Bugs

| ID | Severity | What | State |
| --- | --- | --- | --- |
| BUG-001 | S2 | `/billing/verify` failed: two models shared the name `VerifyIn` (since F1.6) | Fixed in `76df90e`; a guard test now catches repeated model names |
| OBS-01 | – | The journeys took 22 minutes locally against 35 seconds in CI | Open; cause not investigated; not seen in CI |
| OBS-02 | S4 | The site's JavaScript is one 1.1 MB file; the build warns about its size | Open |

No S1 bug was found.

## Release verdict

**Offline: ready. Release: not ready to sign off.**

- Every automated check passes.
- 20 of 66 checks are not run or not done. All of them need a live site, a real outside service, money or
  a person (TS07, TS16, TS18, TS20 and others).
- The launch plan is no-go: 4 of 18 checks pass.

## What the owner does next

1. Go online and run the first real sweep (RM-01, RM-02). Then rerun TS13, TS14 and TS20 on Render.
2. Try each real service once: Claude, Resend, Google, Razorpay test mode (TS07).
3. Screen reader, email apps, other browsers (TS17, TS18).
4. Beta readers and sign-off (TS16).
