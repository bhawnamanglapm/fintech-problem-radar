"""Knowing quickly when something breaks (F11.1).

Alerts: a failed sweep, a failed category, a sweep that added nothing, a failed or stopped email run, a day with no
sweep and the monthly AI limit each make one alert. It is saved (the admin page lists it) and emailed to ALERT_EMAIL,
or to ADMIN_EMAIL when that is empty. Each alert has a key, so the same problem is never sent twice. The sweep's
alert goes out when the sweep ends, hours before the daily email (F8.2c), so an editor hears first.

An alert never stops the work that raised it: any failure here is logged and swallowed.

Health: GET /api/health answers whether the database responds and when the last sweep finished.
"""

import asyncio
import logging
import os
from datetime import datetime, timedelta
from html import escape
from typing import Optional

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from emailer import send_email
from lib.auth import admin_emails
from lib.db import db
from models.schemas import Alert, AlertKind, Health, Spend, utcnow

logger = logging.getLogger(__name__)

SWEEP_MAX_AGE = timedelta(hours=26)  # the sweep runs once a day; later than this, it is overdue
SUBJECT_PREFIX = "[Fintech Radar] "


def recipients() -> list[str]:
    alert = [e.strip() for e in os.environ.get("ALERT_EMAIL", "").split(",") if e.strip()]
    return alert or sorted(admin_emails())


def _admin_link() -> str:
    base = os.environ.get("APP_URL", "").strip().rstrip("/")
    return f"{base}/admin" if base.startswith("https://") else ""


def render(subject: str, lines: list[str]) -> tuple[str, str]:
    """The alert email: the problem in plain lines and a link to the admin page (only on an https site)."""
    link = _admin_link()
    items = "".join(f"<li>{escape(line)}</li>" for line in lines)
    html = (f"<p><strong>{escape(subject)}</strong></p><ul>{items}</ul>"
            + (f'<p><a href="{escape(link)}">Open the admin page</a></p>' if link else "")
            + "<p>Sent by Fintech Problem Radar's monitoring.</p>")
    text = "\n".join([subject, "", *(f"- {line}" for line in lines), "", *([link] if link else [])])
    return html, text


async def raise_alert(key: str, kind: AlertKind, subject: str, lines: list[str]) -> bool:
    """Save and send one alert. False when an alert with this key was already raised."""
    alert = Alert(key=key, kind=kind, subject=subject, lines=[line[:300] for line in lines][:20], at=utcnow())
    try:
        await db.alerts.insert_one(alert.model_dump())
    except DuplicateKeyError:
        return False
    logger.warning("Alert %s: %s | %s", key, subject, " | ".join(alert.lines))
    to = recipients()
    error: Optional[str] = None
    if not to:
        error = "no ALERT_EMAIL or ADMIN_EMAIL is set"
    else:
        html, text = render(alert.subject, alert.lines)
        try:
            await send_email(to=to, subject=SUBJECT_PREFIX + alert.subject, html=html, text=text,
                             idempotency_key=f"alert-{key}")
        except HTTPException as exc:
            error = str(exc.detail)
        except Exception as exc:  # noqa: BLE001 - the email guard, the network
            error = f"{type(exc).__name__}: {exc}"[:200]
    await db.alerts.update_one({"key": key}, {"$set": {"emailed": error is None, "email_error": error}})
    return True


async def _safely(key: str, kind: AlertKind, subject: str, lines: list[str]) -> None:
    try:
        await raise_alert(key, kind, subject, lines)
    except Exception:  # noqa: BLE001
        logger.exception("Could not raise alert %s", key)


def _when(value) -> str:
    return value.strftime("%Y-%m-%d %H:%M UTC") if isinstance(value, datetime) else "unknown time"


async def sweep_alert(run: dict) -> None:
    """After a sweep ends: an alert when it failed, a category failed, or it added no new findings."""
    started = f"Started {_when(run.get('started_at'))} ({run.get('trigger', 'unknown')})."
    if run.get("status") == "failed":
        await _safely(f"sweep:{run['id']}", "sweep_failed", "The sweep failed",
                      [started, f"Error: {run.get('error') or 'unknown'}",
                       "Nothing new reaches the board or the daily email until a sweep works."])
        return
    categories = run.get("categories") or {}
    lines = [f"Category {name} failed: {c.get('error') or 'unknown error'}"
             for name, c in categories.items() if c.get("status") == "failed"]
    if not run.get("added"):
        lines.append(f"The sweep added no new findings ({run.get('found', 0)} found; all were duplicates, "
                     "rejected by the checks or not valid).")
    if lines:
        await _safely(f"sweep:{run['id']}", "sweep_problem", "The sweep had problems", [started, *lines])


async def email_run_alert(summary: dict, at: datetime) -> None:
    """After a daily email run: an alert when any email failed or the run stopped early."""
    if not summary.get("failed") and not summary.get("stopped"):
        return
    lines = [f"Day {summary.get('day')}: sent {summary.get('sent', 0)}, failed {summary.get('failed', 0)}, "
             f"skipped {summary.get('skipped', 0)}."]
    if summary.get("stopped"):
        lines.append(f"The run stopped early: {summary['stopped']}. The next scheduled run carries on.")
    lines.append("The admin page lists who was not sent to and why.")
    await _safely(f"email:{summary.get('day')}:{at:%H%M}", "email_failed", "The daily email had failures", lines)


async def no_sweep_alert(day: str, last_finished: Optional[datetime]) -> None:
    """The email run found no sweep in the last day: the schedule may have stopped."""
    await _safely(f"no-sweep:{day}", "no_sweep", "No sweep in the last day",
                  [f"The last completed sweep finished {_when(last_finished) if last_finished else 'never'}.",
                   "Check the scheduled sweep (GitHub Actions) and the sweep history on the admin page."])


async def limit_alert(spend: Spend) -> None:
    await _safely(f"limit:{spend.month}", "limit_reached", "The monthly AI limit is reached",
                  [f"{spend.month}: ${spend.spent_usd:.2f} spent of ${spend.limit_usd:.2f} on {spend.sweeps} sweeps.",
                   "New sweeps are stopped until next month or until MONTHLY_AI_LIMIT_USD is raised."])


async def recent_alerts(limit: int = 30) -> list[Alert]:
    docs = await db.alerts.find({}, {"_id": 0}).sort("at", -1).limit(limit).to_list(limit)
    return [Alert(**d) for d in docs]


# ---------- health (F11.1b) ----------

async def health_report(now: Optional[datetime] = None) -> Health:
    now = now or utcnow()
    try:
        await asyncio.wait_for(db.command("ping"), timeout=3)
    except Exception:  # noqa: BLE001
        return Health(status="down", database="down")
    last = await db.sweeps.find_one({"status": {"$ne": "running"}}, {"_id": 0, "finished_at": 1, "status": 1},
                                    sort=[("started_at", -1)])
    done = await db.sweeps.find_one({"status": "completed"}, {"_id": 0, "finished_at": 1},
                                    sort=[("finished_at", -1)])
    finished = (done or {}).get("finished_at")
    overdue = finished is None or now - finished > SWEEP_MAX_AGE
    failed = (last or {}).get("status") == "failed"
    return Health(status="degraded" if overdue or failed else "ok", database="ok",
                  last_sweep_at=(last or {}).get("finished_at"), last_sweep_status=(last or {}).get("status"),
                  sweep_overdue=overdue)
