# Running the radar: alerts, health, cost and backups (F11)

## Alerts

These problems each create one alert:
- the sweep failed;
- a category failed;
- the sweep added no new findings;
- a daily email run had failures or stopped early;
- the email run found no sweep in the last 26 hours;
- the monthly AI limit was reached.

Every alert is listed on the admin page. It is also emailed to `ALERT_EMAIL`, or to `ADMIN_EMAIL` when `ALERT_EMAIL` is empty.

- **Timing:** the sweep's alert goes out when the sweep ends, at about 00:35 UTC. That is three hours before the daily email.
- **No repeats:** the same problem is never sent twice.
- **No email set up:** an alert that can't be emailed still appears on the admin page, with the reason.

## Health check

`GET /api/health` answers with:
- `status`: `ok`, `degraded` or `down`;
- `database`;
- `last_sweep_at`;
- `last_sweep_status`;
- `sweep_overdue`: no completed sweep in the last 26 hours.

It returns **503 only when the database does not answer**. A late or failed sweep makes the status `degraded`, but the code stays 200. That way a host's health check won't restart a working server over a sweep.

Point an uptime monitor at this address. To be warned about a late sweep, have it alert on `"status":"degraded"` as well as on errors.

## AI cost and the monthly limit

**What is counted:** every AI call in a sweep. That is the web-search call and each claim check, with their tokens and searches.

**How it is priced:** from the table in `backend/lib/costs.py`:
- tokens at the Claude API model prices cached on 2026-12-10;
- web search at $10 per 1,000 searches.

The admin page shows each sweep's cost and this month's total.

**When the price is a guess:** these cases are shown with "~" and are estimates:
- a model not in the table, which is priced as the dearest one;
- any prompt-cache tokens. The app does not use prompt caching.

**When it can be low:** a call cut off by the time limit reports no usage. A sweep's cost can then be slightly low.

**The limit:** new sweeps stop once this calendar month's (UTC) cost reaches `MONTHLY_AI_LIMIT_USD`.
- It defaults to $30. That is a starting value, not a measured cost.
- Set it once you have seen what a real sweep costs.
- `0` stops every sweep.
- The limit is checked before a sweep starts, so the last sweep of a month can go over it by up to one sweep's cost.

**This is not a billing cap.** Also set a spending limit in the Claude Console.

## Request limits

All limits count requests from one address, except votes.

| What | Limit |
| --- | --- |
| Board pages and searches | 120 a minute |
| Votes on the site | 120 an hour per account |
| Vote links from the email | 120 an hour |
| Approve and Reject links in the review email | 120 an hour |
| Unsubscribe page | 30 an hour |
| One-click unsubscribe | 300 an hour. Mail providers send these from shared servers. |
| Error reports | 5 an hour |
| Sign-in | Its own limits, from F1.6 |

**Which address is counted:** `CF-Connecting-IP`, which Cloudflare sets in front of every Render web service. Without it (local use) the first entry in `X-Forwarded-For` is used; a visitor can fake that one. If the app moves to a host without Cloudflare in front, change `client_ip` in `backend/lib/auth.py`.

## Backups

`backend/backup.py` uses only what the app already installs. It works on the database named by `MONGO_URL` and `DB_NAME`.

```
python backup.py dump FOLDER                # every collection to FOLDER, as Extended JSON
python backup.py check FOLDER               # restore into a scratch database, compare every document, delete it
python backup.py restore FOLDER --into NEW  # restore into an empty database, then point DB_NAME at it
```

**What a backup holds:** email addresses, consent records and votes. Keep it somewhere private:
- never in this repository (`backups/` is ignored by git);
- never as a CI artifact of this public repository.

**What it leaves out:** short-lived sign-in data (`auth_hits`, `login_tokens`, `oauth_states` and `review_links`) and `push_subscriptions` (turn notifications on again after a restore).

**What it doesn't copy:** indexes. The app creates them when it starts.

**Still to do on the real database:**
- Choose where backups run and are kept. Either your database host's own backups, if your plan includes them, or `backup.py dump` run on a schedule somewhere private.
- Run `backup.py check` once on a real backup, and note the date here.

The check has so far run only on the empty local database and in the tests (`backend/tests/test_backup.py`).
