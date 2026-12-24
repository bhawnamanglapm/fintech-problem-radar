"""Digest emails: category counts + headlines since each member's last digest."""

import logging
from datetime import timedelta
from html import escape

from fastapi import HTTPException
from pydantic import ValidationError

from emailer import EMAIL_FROM_NAME, send_email
from lib.db import db
from lib.members import IN_ENV, has_pro_access
from models.schemas import CATEGORIES, CHOOSABLE_MARKETS, Prefs, utcnow

logger = logging.getLogger(__name__)

CATEGORY_LABELS = {"customer_pain": "Customer pain", "regulation": "Regulation",
                   "outage": "Outages & app failures", "industry": "Industry"}
# Sweep slot index (0-4, one per scheduled sweep) -> which digest frequencies receive it.
SLOT_MAP = {1: [0], 2: [0, 2], 3: [0, 2, 4], 4: [0, 1, 2, 4], 5: [0, 1, 2, 3, 4]}
SWEEP_HOURS_UTC = [0, 5, 10, 15, 20]


def slot_for_now() -> int:
    hour = utcnow().hour
    return min(range(len(SWEEP_HOURS_UTC)), key=lambda i: abs(SWEEP_HOURS_UTC[i] - hour))


def render_digest(member: dict, findings: list[dict], base: str) -> tuple[str, str]:
    pro = has_pro_access(member)
    counts = {c: 0 for c in CATEGORIES}
    for f in findings:
        counts[f["category"]] = counts.get(f["category"], 0) + 1
    count_cells = "".join(
        f'<td style="padding:10px;border:1px solid #1e293b;font-family:Arial,sans-serif;color:#e2e8f0">'
        f'<div style="font-size:22px;font-weight:bold">{counts[c]}</div>'
        f'<div style="font-size:12px;color:#94a3b8">{escape(CATEGORY_LABELS[c])}</div></td>' for c in CATEGORIES)
    rows = []
    for f in sorted(findings, key=lambda x: (-x["severity"], x["title"]))[:20]:
        title = escape(f["title"])
        if pro:
            title = f'<a href="{escape(base)}/finding/{escape(f["id"])}" style="color:#38bdf8;text-decoration:none">{title}</a>'
        rows.append(
            f'<tr><td style="padding:8px 0;border-bottom:1px solid #1e293b;font-family:Arial,sans-serif;font-size:14px;color:#e2e8f0">'
            f'<span style="color:#94a3b8;font-size:12px">{escape(CATEGORY_LABELS.get(f["category"], ""))} · '
            f'severity {int(f["severity"])}/5 · {escape(f.get("market") or "")}</span><br>{title}</td></tr>')
    cta = (f'<a href="{escape(base)}/live" style="color:#38bdf8">Open the live board</a>' if pro else
           f'<a href="{escape(base)}/pricing" style="color:#38bdf8">Get Pro for the full board</a>')
    html = (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#0b0f17">'
        '<tr><td style="padding:28px">'
        f'<p style="font-family:Arial,sans-serif;font-size:12px;letter-spacing:2px;color:#10b981;margin:0">{escape(EMAIL_FROM_NAME.upper())}</p>'
        f'<h1 style="font-family:Arial,sans-serif;font-size:22px;color:#f8fafc;margin:8px 0 16px">{len(findings)} new fintech problem{'' if len(findings) == 1 else 's'} found</h1>'
        f'<table role="presentation" cellpadding="0" cellspacing="0" style="border-collapse:collapse"><tr>{count_cells}</tr></table>'
        f'<table role="presentation" width="100%" style="margin-top:18px">{"".join(rows)}</table>'
        f'<p style="font-family:Arial,sans-serif;font-size:14px;margin-top:18px">{cta}</p>'
        '<p style="font-family:Arial,sans-serif;font-size:12px;color:#64748b;margin-top:24px">These items are gathered by an AI model with web search '
        'and are not verified. Check each source before you act.<br>'
        f'Sent by {escape(EMAIL_FROM_NAME)}. We never ask for your password or card details by email. '
        f'<a href="{escape(base)}/unsubscribe?token={escape(member.get("unsub_token", ""))}" style="color:#94a3b8">Unsubscribe</a></p>'
        '</td></tr></table>')
    subject = f"{EMAIL_FROM_NAME}: {len(findings)} new fintech problem{'' if len(findings) == 1 else 's'}"
    return subject, html


def render_welcome(member: dict, base: str) -> str:
    b = escape(base)
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#0b0f17">'
        '<tr><td style="padding:28px;font-family:Arial,sans-serif;color:#e2e8f0">'
        f'<p style="font-size:12px;letter-spacing:2px;color:#10b981;margin:0">{escape(EMAIL_FROM_NAME.upper())}</p>'
        '<h1 style="font-size:22px;color:#f8fafc;margin:8px 0 14px">Your radar is on</h1>'
        '<p style="font-size:14px;line-height:1.6">Thanks for joining. Several times a day an AI model with web search looks for '
        'real fintech problems: what customers complain about, new rules from regulators, outages and broken apps, and shifts in the industry.</p>'
        '<p style="font-size:14px;line-height:1.6">You will get one digest a day with how many findings landed in each category and their headlines. '
        f'Pro members get the live board, detail pages, trends and up to five digests a day.</p>'
        f'<p style="font-size:14px"><a href="{b}/demo" style="color:#38bdf8">Open the sample demo</a> &nbsp;·&nbsp; '
        f'<a href="{b}/pricing" style="color:#38bdf8">See Pro</a></p>'
        f'<p style="font-size:12px;color:#64748b;margin-top:24px">Sent by {escape(EMAIL_FROM_NAME)}. We never ask for your password '
        f'or card details by email. <a href="{b}/unsubscribe?token={escape(member.get("unsub_token", ""))}" style="color:#94a3b8">Unsubscribe</a></p>'
        '</td></tr></table>')


async def findings_for(member: dict, since) -> list[dict]:
    # Published findings only, by when they went public (F5.1b): one an editor approves days after the sweep
    # found it still reaches the next digest.
    # The member's categories and markets choose what goes in, free or Pro (F7.2). A Global finding spans
    # several markets, so it goes to everyone with any market; with all five chosen nothing is left out.
    q: dict = {"is_demo": False, "status": "published", "published_at": {"$gt": since}}
    try:
        prefs = Prefs(**(member.get("prefs") or {}))
    except ValidationError:  # an old or damaged setting must not stop everyone's email
        prefs = Prefs()
    if set(prefs.categories) != set(CATEGORIES):
        q["category"] = {"$in": prefs.categories or CATEGORIES}
    if prefs.markets and set(prefs.markets) != set(CHOOSABLE_MARKETS):
        q["market"] = {"$in": [*prefs.markets, "Global"]}
    return await db.findings.find(q, {"_id": 0}).sort("published_at", -1).limit(200).to_list(200)


async def send_digest_to(member: dict, base: str, run_key: str) -> bool:
    since = member.get("last_digest_at") or (utcnow() - timedelta(days=1))
    findings = await findings_for(member, since)
    if not findings or not member.get("email"):
        return False
    subject, html = render_digest(member, findings, base)
    await send_email(to=[member["email"]], subject=subject, html=html,
                     idempotency_key=f"digest-{member['user_id']}-{run_key}")
    await db.users.update_one({"user_id": member["user_id"]}, {"$set": {"last_digest_at": utcnow()}})
    return True


async def send_scheduled_digests(base: str, slot: int, run_key: str) -> int:
    sent = 0
    async for member in db.users.find({**IN_ENV, "prefs.email_on": True, "email": {"$nin": [None, ""]}}, {"_id": 0}):
        member["role"] = member.get("role") or "member"
        per_day = (member.get("prefs") or {}).get("digest_per_day", 1) if has_pro_access(member) else 1
        if slot not in SLOT_MAP.get(per_day, [0]):
            continue
        try:
            if await send_digest_to(member, base, run_key):
                sent += 1
        except HTTPException as exc:
            logger.warning("Digest to %s stopped: %s", member["user_id"], exc.detail)
            if exc.status_code in (429, 503):
                break  # rate limit / billing: stop this run, the next sweep picks up the rest
        except ValueError as exc:
            logger.error("Digest blocked by email guard: %s", exc)
    logger.info("Digest slot %s: %s emails sent", slot, sent)
    return sent
