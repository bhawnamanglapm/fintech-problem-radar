# Backend tests

## Running them

Start the backend with empty AI and email keys, then run every test. A normal run is free: nothing calls the real AI, sends email, takes a payment or opens a web page.

```
cd backend
ANTHROPIC_API_KEY= RESEND_API_KEY= .venv/Scripts/python.exe -m uvicorn server:app --port 8001
.venv/Scripts/python.exe -m pytest -q
```

**Two kinds of test:**
- **HTTP tests** call the running backend on port 8001, or `BACKEND_URL`.
- **In-process tests** call the code directly.

**The database:** both use the database in `MONGO_URL` / `DB_NAME`. Every test removes what it adds. Only the short-lived `auth_hits` rate-limit rows remain, and they expire on their own.

## Fakes, and the guard that enforces them (F12.1c)

| Outside service | How tests replace it |
| --- | --- |
| The AI's sweep search | `lib.sweep._ask_model` is patched with a pretend AI that returns set answers (`pretend_ai` in the sweep tests). |
| The AI's claim check | Patched to always pass in `conftest.py`. `test_claims.py` replaces the AI client with a pretend one. |
| Web pages (source check) | Patched to always pass in `conftest.py`. `test_checks.py` uses `httpx.MockTransport` and a pretend DNS lookup. |
| Email (Resend) | `test_emailer.py` uses `httpx.MockTransport`. Other tests patch `send_email`. The test backend runs with `RESEND_API_KEY` empty. |
| Failure alerts | `conftest.py` collects them in a list (`caught_alerts`). `test_monitoring.py` tests the real one with a pretend sender. |
| Sign-in | Tests make a one-time sign-in link straight in the database and verify it (`_sign_in_by_link` in `test_auth.py`). No email is sent. Google sign-in is tested only when the backend has it set up. |
| Payments | Not called. The billing routes (Razorpay) have no tests yet; the network guard would stop a real call. |

**The network guard:** `no_real_network` in `conftest.py` runs for every test and refuses any request to a host other than this computer. It raises `RealNetworkBlocked`.
- **What it covers:** both `httpx` and `httpx2`, which the Anthropic SDK uses.
- **What still works:** `httpx.MockTransport` and patched clients are not affected.
- **What it catches:** a forgotten fake fails loudly instead of spending money or sending email. `test_rules.py` checks the guard itself.

**The one paid test:** `test_claims_live.py` is marked `paid`. It runs only with `RUN_PAID_TESTS=1` and a real `ANTHROPIC_API_KEY`.

## Where each main rule is tested (F12.1a, F12.1b)

**Findings**

| Rule | Tests |
| --- | --- |
| Reading the AI's answer, cleaning each item | `test_rules.py`, `test_sweep_prompt.py` |
| Dates: real calendar dates, page date, at most 14 days old | `test_rules.py`, `test_checks.py`, `test_finding_fields.py` |
| Duplicates: same link, same title, same story from another publisher | `test_dedupe.py` |
| Sensitive claims (fraud, breach, insolvency, misconduct) never publish automatically | `test_publish.py`, `test_claims.py` |
| Status changes: approve, reject, withdraw, edit with a correction note, history | `test_review.py` |
| Only published findings are public | `test_public_status.py` |

**Accounts and email**

| Rule | Tests |
| --- | --- |
| Consent: email off by default, consent recorded with its wording version | `test_privacy.py` |
| Deleting an account | `test_privacy.py` |
| Unsubscribe: link, one-click, withdrawal recorded | `test_privacy.py`, `test_email_failures.py` |
| Email selection: severity, market mix, never repeated, quiet days | `test_daily_email.py`, `test_market_prefs.py` |
| One email a day, retries, bounces | `test_daily_schedule.py`, `test_email_failures.py` |
| Sign-in, sessions, roles | `test_auth.py`, `test_security.py` |

**Monitoring and security**

| Rule | Tests |
| --- | --- |
| Alerts, health check, cost and the monthly limit | `test_monitoring.py` |
| Request limits, admin routes closed to others | `test_security.py` |

Browser tests of whole journeys are in `tests/e2e/` at the top of the repository.
