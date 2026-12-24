"""The daily email (F8): up to 8 published findings a member hasn't been sent before, picked by severity with a
mix of markets, each with a two-line problem, its source and the product idea. Fewer than 3 make a short
quiet-day email instead.

Alerts (F15.2): new published findings that match a saved view with its alert on come first, under the view's
name, in up to ALERT_MAX of the 8 places. Alerts never send an email of their own, so a person gets at most one
email a day however many alerts match (F15.2b), and the email consent and unsubscribe cover them."""

import logging
from collections import Counter
from datetime import timedelta
from html import escape
from urllib.parse import quote, urlencode, urlparse

from fastapi import HTTPException
from pydantic import ValidationError
from pymongo import ReturnDocument
from pymongo.errors import BulkWriteError, DuplicateKeyError

from email_guard import _HOSTISH, _assert_safe_email, _host_ok, _same_site
from emailer import EMAIL_FROM_NAME, send_email
from lib.dates import today_iso
from lib.db import db
from lib import monitoring
from lib.feedback import vote_link
from lib.members import IN_ENV, effective_role, is_pro, pro_gate_on
from models.schemas import CATEGORIES, CHOOSABLE_MARKETS, MARKETS, Prefs, ViewFilters, utcnow
from routers.findings import build_query

logger = logging.getLogger(__name__)

CATEGORY_LABELS = {"customer_pain": "Customer pain", "regulation": "Regulation",
                   "outage": "Outages & app failures", "industry": "Industry"}
MAX_ITEMS = 8         # findings in one email
QUIET_BELOW = 3       # fewer than this makes a quiet-day email
PER_MARKET = 3        # at most this many from one market while others are waiting
LOOKBACK_DAYS = 3     # findings published this recently can go in, if that person hasn't had them
PROBLEM_CHARS = 220   # about two lines of the problem
IDEA_CHARS = 160
ALERT_MAX = 5         # places in one email that alert matches can take (F15.2b)
ALERT_PER_VIEW = 2    # at most this many from one alert while other alerts have matches waiting
ALERT_VIEWS_MAX = 30  # as many as anyone can save

# Plain colours on a light card: they read the same in Gmail and Outlook, in light and dark mode.
FONT = "font-family:Arial,Helvetica,sans-serif"
INK, MUTED, LINK, RULE = "#0f172a", "#475569", "#0369a1", "#e2e8f0"


def _prefs(member: dict) -> Prefs:
    try:
        return Prefs(**(member.get("prefs") or {}))
    except ValidationError:  # an old or damaged setting must not stop the email
        return Prefs()


def _query(prefs: Prefs, since) -> dict:
    """Published live findings since `since`, in the member's categories and markets (F7.2). A Global finding
    spans several markets, so any market choice includes it; with all five chosen nothing is left out."""
    q: dict = {"is_demo": False, "status": "published", "published_at": {"$gt": since}}
    if set(prefs.categories) != set(CATEGORIES):
        q["category"] = {"$in": prefs.categories or CATEGORIES}
    if prefs.markets and set(prefs.markets) != set(CHOOSABLE_MARKETS):
        q["market"] = {"$in": [*prefs.markets, "Global"]}
    return q


async def findings_for(member: dict, since) -> list[dict]:
    """Published findings by when they went public (F5.1b), in the member's choices, newest first."""
    return await db.findings.find(_query(_prefs(member), since), {"_id": 0}) \
        .sort("published_at", -1).limit(200).to_list(200)


def _rank(f: dict) -> tuple:
    published = f.get("published_at")
    return (-int(f.get("severity") or 0), -(published.timestamp() if published else 0), f.get("id", ""))


def pick(findings: list[dict], limit: int = MAX_ITEMS) -> list[dict]:
    """Up to `limit` findings, most severe first (F8.1a). A market gets at most PER_MARKET places while
    findings from other markets are waiting; places left over go to the next most severe."""
    ranked = sorted(findings, key=_rank)
    chosen, waiting, per = [], [], Counter()
    for f in ranked:
        market = f.get("market") or "Unknown"
        if len(chosen) < limit and per[market] < PER_MARKET:
            chosen.append(f)
            per[market] += 1
        else:
            waiting.append(f)
    chosen += waiting[:limit - len(chosen)]
    return sorted(chosen, key=_rank)


async def already_sent(user_id: str, finding_ids: list[str]) -> set[str]:
    docs = db.sent_findings.find({"user_id": user_id, "finding_id": {"$in": finding_ids}}, {"_id": 0, "finding_id": 1})
    return {d["finding_id"] async for d in docs}


# ---------- alerts (F15.2) ----------

def alerts_allowed(member: dict) -> bool:
    """Alerts belong to saved views, a Pro feature: everyone has them while the Pro gate is off."""
    return not pro_gate_on() or is_pro(member) or effective_role(member.get("role")) == "admin"


def view_link(base: str, filters: dict) -> str:
    """The live board with the view's filters, as the board's own address holds them."""
    shown = {k: v for k, v in filters.items() if v and not (k == "sort" and v == "newest")}
    return f"{base}/live" + (f"?{urlencode(shown)}" if shown else "")


def _alert_query(filters: ViewFilters, since) -> dict:
    """The board's own query for the view (so an alert matches exactly what the view shows), published since."""
    def listed(v: str) -> list[str]:
        return [x for x in v.split(",") if x]
    q = build_query(False, filters.q, listed(filters.category), filters.severity_min,
                    [m for m in listed(filters.market) if m in MARKETS], filters.brand)
    return {**q, "published_at": {"$gt": since}}


async def alert_matches(member: dict, since) -> list[tuple[dict, list[dict]]]:
    """(view, its matches newest first) for each of this person's views with the alert on, oldest view first."""
    if not alerts_allowed(member):
        return []
    views = await db.saved_views.find({"user_id": member["user_id"], "alert": True}, {"_id": 0}) \
        .sort("created_at", 1).to_list(ALERT_VIEWS_MAX)
    out = []
    for view in views:
        try:
            filters = ViewFilters(**(view.get("filters") or {}))
        except ValidationError:  # a damaged view must not stop the email
            continue
        docs = await db.findings.find(_alert_query(filters, since), {"_id": 0}) \
            .sort("published_at", -1).limit(50).to_list(50)
        out.append((view, docs))
    return out


def pick_alerts(matches: list[tuple[dict, list[dict]]], sent: set[str], base: str,
                limit: int = ALERT_MAX) -> list[dict]:
    """Up to `limit` alert findings, newest first within each view; each view gets ALERT_PER_VIEW places while
    others have matches waiting, and places left over go back round. A finding that matches several views
    appears once, under the first. Each chosen finding is a copy carrying the view's name and board link."""
    chosen: list[dict] = []
    taken = set(sent)
    queues = [(v, [d for d in docs if d["id"] not in sent]) for v, docs in matches]
    for per_view in (ALERT_PER_VIEW, limit):
        for view, docs in queues:
            mine = sum(1 for c in chosen if c["alert_view"] == view["id"])
            for d in docs:
                if len(chosen) >= limit or mine >= per_view:
                    break
                if d["id"] in taken:
                    continue
                chosen.append({**d, "alert": view["name"], "alert_view": view["id"],
                               "alert_link": view_link(base, view.get("filters") or {})})
                taken.add(d["id"])
                mine += 1
    order = {v["id"]: i for i, (v, _) in enumerate(queues)}
    return sorted(chosen, key=lambda c: (order[c["alert_view"]], _rank(c)))


async def choose_for(member: dict, now=None, base: str = "") -> list[dict]:
    """What this person's email would hold now: first new findings matching their alerts (F15.2), then recent
    findings in their choices, minus any they were already sent (F8.1b), picked by severity with a mix of
    markets, MAX_ITEMS in all."""
    now = now or utcnow()
    since = now - timedelta(days=LOOKBACK_DAYS)
    recent = await findings_for(member, since)
    matches = await alert_matches(member, since)
    ids = {f["id"] for f in recent} | {d["id"] for _, docs in matches for d in docs}
    sent = await already_sent(member["user_id"], list(ids))
    alerts = pick_alerts(matches, sent, base)
    skip = sent | {a["id"] for a in alerts}
    return alerts + pick([f for f in recent if f["id"] not in skip], MAX_ITEMS - len(alerts))


async def record_sent(user_id: str, findings: list[dict], day: str) -> None:
    """Remember what went to this person, so it is never sent again (F8.1b)."""
    if not findings:
        return
    rows = [{"user_id": user_id, "finding_id": f["id"], "day": day, "sent_at": utcnow()} for f in findings]
    try:
        await db.sent_findings.insert_many(rows, ordered=False)
    except BulkWriteError:  # some were recorded already: the unique index keeps one row each
        pass


# ---------- rendering ----------

def _cut(text: str, limit: int) -> str:
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(",.;:") + "…"


def _https_ok(url: str) -> bool:
    low = (url or "").strip().lower()
    host = urlparse(low).hostname or ""
    return low.startswith("https://") and _host_ok(host) and urlparse(low).username is None


def _anchor(href: str, text: str, fallback: str) -> str:
    """A link whose visible text never names another site (the email guard refuses that, G3)."""
    host = urlparse(href.lower()).hostname or ""
    if any(not _same_site(m.group(1).lower(), host) for m in _HOSTISH.finditer(text)):
        text = fallback
    return f'<a href="{escape(href)}" style="color:{LINK};text-decoration:underline">{escape(text)}</a>'


def _vote_html(f: dict, base: str, member: dict | None) -> str:
    """Useful? Yes · No (F10.1c). Each link opens a page that asks to confirm, so link scanners don't vote."""
    yes, no = (vote_link(base, member, f["id"], v) if member else None for v in (True, False))
    if not yes or not no:
        return ""
    return (f' &nbsp;·&nbsp; Useful? <a href="{escape(yes)}" style="color:{LINK}">Yes</a> '
            f'/ <a href="{escape(no)}" style="color:{LINK}">No</a>')


def _item_html(f: dict, base: str, member: dict | None = None) -> str:
    meta = " · ".join(x for x in (CATEGORY_LABELS.get(f["category"], ""), f.get("market") or "",
                                  f"severity {int(f['severity'])}/5") if x)
    source_name = f.get("source_name") or (urlparse(f.get("source_url") or "").hostname or "the source")
    if _https_ok(f.get("source_url", "")):
        source = _anchor(f["source_url"], source_name, "Read the source")
    else:  # not a safe https link: name it without a link
        source = escape(source_name)
    when = f' · {escape(f["published_date"])}' if f.get("published_date") else ""
    page = _anchor(f"{base}/finding/{f['id']}", "Open the finding", "Open the finding")
    idea = (f'<p style="{FONT};font-size:14px;line-height:1.5;color:{INK};margin:8px 0 0">'
            f'<strong>Product idea:</strong> {escape(_cut(f.get("product_idea", ""), IDEA_CHARS))}</p>'
            if f.get("product_idea") else "")
    return (
        f'<tr><td style="padding:16px 0;border-bottom:1px solid {RULE}">'
        f'<p style="{FONT};font-size:12px;color:{MUTED};margin:0">{escape(meta)}</p>'
        f'<p style="{FONT};font-size:16px;font-weight:bold;line-height:1.35;color:{INK};margin:4px 0 0">{escape(f["title"])}</p>'
        f'<p style="{FONT};font-size:14px;line-height:1.5;color:{INK};margin:6px 0 0">{escape(_cut(f.get("summary", ""), PROBLEM_CHARS))}</p>'
        f'{idea}'
        f'<p style="{FONT};font-size:13px;color:{MUTED};margin:8px 0 0">Source: {source}{when} &nbsp;·&nbsp; {page}'
        f'{_vote_html(f, base, member)}</p>'
        '</td></tr>')


def _item_text(f: dict, base: str, member: dict | None = None) -> str:
    lines = [f"{CATEGORY_LABELS.get(f['category'], '')} · {f.get('market') or ''} · severity {int(f['severity'])}/5",
             f["title"], _cut(f.get("summary", ""), PROBLEM_CHARS)]
    if f.get("product_idea"):
        lines.append(f"Product idea: {_cut(f['product_idea'], IDEA_CHARS)}")
    lines.append(f"Source: {f.get('source_name') or ''} {f.get('source_url') or ''}".strip())
    lines.append(f"Finding: {base}/finding/{f['id']}")
    yes = vote_link(base, member, f["id"], True) if member else None
    if yes:
        lines.append(f"Useful? Yes: {yes}  No: {vote_link(base, member, f['id'], False)}")
    return "\n".join(lines)


def safe_items(findings: list[dict], base: str) -> list[dict]:
    """Findings whose part of the email passes the email guard. Fintech text can trip it (a summary that
    mentions a CVV, a source on a link shortener), and one finding must not stop the whole email."""
    kept = []
    for f in findings:
        try:
            _assert_safe_email("", _item_html(f, base))
            kept.append(f)
        except ValueError as exc:
            logger.warning("Finding %s left out of the email: %s", f.get("id"), exc)
    return kept


def alert_name(name: str) -> str:
    """A saved view's name as the email shows it. People type these, so a name the email guard would refuse (one
    asking for a password, say) becomes "your saved view" rather than stopping the whole email."""
    name = " ".join((name or "").split())[:60]
    try:
        _assert_safe_email(name, f"<p>{escape(name)}</p>")
    except ValueError:
        return "your saved view"
    return name or "your saved view"


def _alert_groups(findings: list[dict]) -> list[tuple[str, str, list[dict]]]:
    """(name, board link, findings) for each alert, in the order the findings come."""
    groups: dict[str, tuple[str, str, list[dict]]] = {}
    for f in findings:
        if f.get("alert"):
            groups.setdefault(f["alert_view"], (alert_name(f["alert"]), f["alert_link"], []))[2].append(f)
    return list(groups.values())


def _section_html(title: str, link: str | None = None) -> str:
    more = f' &nbsp;·&nbsp; {_anchor(link, "See all matches", "See all matches")}' if link and _https_ok(link) else ""
    return (f'<tr><td style="padding:20px 0 0"><p style="{FONT};font-size:13px;font-weight:bold;color:#047857;'
            f'margin:0">{escape(title)}{more}</p></td></tr>')


def render_digest(member: dict, findings: list[dict], base: str) -> tuple[str, str, str]:
    """(subject, html, text) for one person's email. With fewer than QUIET_BELOW findings it is a short
    quiet-day note (F8.1c). Alert matches (F15.2) come first, under each alert's name."""
    b = escape(base)
    n = len(findings)
    groups = _alert_groups(findings)
    rest = [f for f in findings if not f.get("alert")]
    k = n - len(rest)
    quiet = n < QUIET_BELOW
    if quiet:
        subject = f"{EMAIL_FROM_NAME}: a quiet day"
        heading = "A quiet day"
        lead = ("No new fintech problems passed our checks since your last email." if n == 0 else
                f"Only {n} new fintech problem{'' if n == 1 else 's'} passed our checks since your last email.")
    else:
        subject = f"{EMAIL_FROM_NAME}: {n} fintech problems today" + (f", {k} from your alerts" if k else "")
        heading = f"{n} fintech problems today"
        lead = "Picked by severity across your markets and categories. Each one links to its source."
    if k:
        lead += f" {k} match{'es' if k > 1 else ''} your alerts."
    unsub = f"{base}/unsubscribe?token={member.get('unsub_token', '')}"
    rows = "".join(_section_html(f"Alert: {name}", link) + "".join(_item_html(f, base, member) for f in fs)
                   for name, link, fs in groups)
    if groups and rest:
        rows += _section_html("More fintech problems")
    rows += "".join(_item_html(f, base, member) for f in rest)
    alerts_note = (f'Alerts come from your saved views: <a href="{b}/live" style="color:#64748b">change or turn them '
                   'off on the live board</a>.<br>' if k else "")
    html = (
        f'<div style="display:none;max-height:0;overflow:hidden">{escape(lead)}</div>'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f1f5f9">'
        '<tr><td align="center" style="padding:24px 12px">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
        'style="max-width:600px;background:#ffffff;border:1px solid #e2e8f0;border-radius:8px">'
        '<tr><td style="padding:24px">'
        f'<p style="{FONT};font-size:12px;letter-spacing:2px;color:#047857;margin:0">{escape(EMAIL_FROM_NAME.upper())}</p>'
        f'<h1 style="{FONT};font-size:22px;line-height:1.3;color:{INK};margin:8px 0 6px">{escape(heading)}</h1>'
        f'<p style="{FONT};font-size:14px;line-height:1.5;color:{MUTED};margin:0">{escape(lead)}</p>'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin-top:8px">{rows}</table>'
        f'<p style="{FONT};font-size:14px;margin:18px 0 0"><a href="{b}/live" style="color:{LINK}">Open the live board</a> '
        f'&nbsp;·&nbsp; <a href="{b}/account" style="color:{LINK}">Choose your markets and categories</a></p>'
        f'<p style="{FONT};font-size:12px;line-height:1.5;color:#64748b;margin:22px 0 0">Summaries and product ideas are '
        'written by an AI model and may contain errors. Check each source before you act. '
        'This is not legal or investment advice.<br>'
        f'{alerts_note}Sent by {escape(EMAIL_FROM_NAME)} because you asked for the daily email. We never ask for your '
        f'password or card details by email. <a href="{b}/account" style="color:#64748b">Change what you get</a> '
        '&nbsp;·&nbsp; '
        f'<a href="{escape(unsub)}" style="color:#64748b">Unsubscribe</a></p>'
        '</td></tr></table></td></tr></table>')
    parts = []
    for name, link, fs in groups:
        parts.append(f"ALERT: {name}\nSee all matches: {link}")
        parts += [_item_text(f, base, member) for f in fs]
    if groups and rest:
        parts.append("MORE FINTECH PROBLEMS")
    parts += [_item_text(f, base, member) for f in rest]
    text = "\n\n".join([
        heading, lead, *parts,
        f"Open the live board: {base}/live",
        *([f"Alerts come from your saved views. Change or turn them off on the live board: {base}/live"] if k else []),
        "Summaries and product ideas are written by an AI model and may contain errors. Check each source before you act. "
        "This is not legal or investment advice.",
        f"Change what you get: {base}/account",
        f"Unsubscribe: {unsub}"])
    return subject, html, text


def render_welcome(member: dict, base: str) -> str:
    b = escape(base)
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#0b0f17">'
        '<tr><td style="padding:28px;font-family:Arial,sans-serif;color:#e2e8f0">'
        f'<p style="font-size:12px;letter-spacing:2px;color:#10b981;margin:0">{escape(EMAIL_FROM_NAME.upper())}</p>'
        '<h1 style="font-size:22px;color:#f8fafc;margin:8px 0 14px">Your daily email is on</h1>'
        '<p style="font-size:14px;line-height:1.6">Thanks for signing up. Every day an AI model with web search looks for '
        'real fintech problems: what customers complain about, new rules from regulators, outages and broken apps, and shifts in the industry.</p>'
        '<p style="font-size:14px;line-height:1.6">You will get one short email a day with up to 8 of the most severe problems '
        'in your markets and categories, each with its source and a product idea. Choose your markets on your account page.</p>'
        f'<p style="font-size:14px"><a href="{b}/live" style="color:#38bdf8">Open the live board</a> &nbsp;·&nbsp; '
        f'<a href="{b}/account" style="color:#38bdf8">Choose your markets</a></p>'
        f'<p style="font-size:12px;color:#64748b;margin-top:24px">Sent by {escape(EMAIL_FROM_NAME)}. We never ask for your password '
        f'or card details by email. <a href="{b}/unsubscribe?token={escape(member.get("unsub_token", ""))}" style="color:#94a3b8">Unsubscribe</a></p>'
        '</td></tr></table>')


# ---------- sending (F8.2) ----------

REVIEW_TIME = timedelta(minutes=60)   # the least time between a sweep finishing and the email (F8.2c)
SWEEP_FRESH = timedelta(hours=26)     # without a sweep this recent, a quiet-day note would mislead
TEMPORARY = (429, 502, 503)           # failures worth another try the same day (F8.3b)
MAX_ATTEMPTS = 3
STUCK = timedelta(minutes=30)         # a send still "sending" after this was cut off, and may be tried again


def unsubscribe_headers(member: dict, base: str) -> dict[str, str]:
    """One-click unsubscribe (RFC 8058, F8.3c): mail apps show their own Unsubscribe button and post to the
    link, which turns the daily email off without a sign-in."""
    token = member.get("unsub_token")
    if not token:
        return {}
    return {"List-Unsubscribe": f"<{base}/api/unsubscribe/one-click?token={quote(token)}>",
            "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}


def build(member: dict, base: str, findings: list[dict]) -> tuple[list[dict], str, str, str]:
    kept = safe_items(findings, base)
    return (kept, *render_digest(member, kept, base))


async def send_digest_to(member: dict, base: str, day: str, record: bool = True) -> bool:
    """Send this person's email now, without the once-a-day check. Only the admin's test uses it, with
    record=False, so their real email still holds the same findings."""
    if not member.get("email"):
        return False
    findings, subject, html, text = build(member, base, await choose_for(member, base=base))
    key = f"daily-{member['user_id']}-{day}" if record else f"test-{member['user_id']}-{utcnow():%Y%m%d%H%M}"
    await send_email(to=[member["email"]], subject=subject, html=html, text=text,
                     email_headers=unsubscribe_headers(member, base), idempotency_key=key)
    if record:
        await record_sent(member["user_id"], findings, day)
    return True


async def _claim(user_id: str, day: str) -> dict | None:
    """One email per person per day (F8.2): the first run to write this row sends; any other run that day,
    or the same run twice, finds it there and sends nothing. The exception is a temporary failure, or a send
    cut off mid-way: a later run tries again, up to MAX_ATTEMPTS (F8.3b). Returns the row to send with."""
    now = utcnow()
    row = {"user_id": user_id, "day": day, "status": "sending", "attempts": 1, "created_at": now, "updated_at": now}
    try:
        await db.digest_sends.insert_one(dict(row))
        return row
    except DuplicateKeyError:
        return await db.digest_sends.find_one_and_update(
            {"user_id": user_id, "day": day, "attempts": {"$lt": MAX_ATTEMPTS},
             "$or": [{"status": "failed", "code": {"$in": list(TEMPORARY)}},
                     {"status": "sending", "updated_at": {"$lt": now - STUCK}}]},
            {"$set": {"status": "sending", "updated_at": now}, "$inc": {"attempts": 1}},
            projection={"_id": 0}, return_document=ReturnDocument.AFTER)


ALERT_KEYS = ("alert", "alert_view", "alert_link")


async def _planned(member: dict, row: dict, base: str) -> list[dict]:
    """The findings for this send. A retry uses the ones the first attempt planned, in the same order and with the
    same alert labels, so if that attempt did reach Resend, the same idempotency key and the same email make sure
    it isn't sent twice."""
    if row.get("planned"):
        docs = {d["id"]: d for d in await db.findings.find(
            {"id": {"$in": row["planned"]}, "status": "published"}, {"_id": 0}).to_list(50)}
        labels = row.get("planned_alerts") or {}
        planned = [{**docs[i], **labels.get(i, {})} for i in row["planned"] if i in docs]
        return [f for f in planned if f.get("alert")] + sorted((f for f in planned if not f.get("alert")), key=_rank)
    findings = await choose_for(member, base=base)
    await db.digest_sends.update_one({"user_id": member["user_id"], "day": row["day"]}, {"$set": {
        "planned": [f["id"] for f in findings],
        "planned_alerts": {f["id"]: {k: f[k] for k in ALERT_KEYS} for f in findings if f.get("alert")}}})
    return findings


async def _finish(user_id: str, day: str, status: str, **fields) -> None:
    await db.digest_sends.update_one({"user_id": user_id, "day": day},
                                     {"$set": {"status": status, "updated_at": utcnow(), **fields}})


async def send_daily_email(member: dict, base: str, day: str, sweep_fresh: bool = True) -> str:
    """This person's email for `day`: "sent", "skipped", "failed" or "already" (sent or tried before today).
    A 429 or 503 from the email service is raised after it is recorded, so the run can stop."""
    uid = member["user_id"]
    row = await _claim(uid, day)
    if row is None:
        return "already"
    try:
        findings, subject, html, text = build(member, base, await _planned(member, row, base))
        if len(findings) < QUIET_BELOW and not sweep_fresh:
            await _finish(uid, day, "skipped", reason="no recent sweep")
            return "skipped"
        email_id = await send_email(to=[member["email"]], subject=subject, html=html, text=text,
                                    email_headers=unsubscribe_headers(member, base),
                                    idempotency_key=f"daily-{uid}-{day}")
    except HTTPException as exc:
        await _finish(uid, day, "failed", reason=str(exc.detail), code=exc.status_code,
                      temporary=exc.status_code in TEMPORARY)
        if exc.status_code in (429, 503):
            raise
        return "failed"
    except ValueError as exc:  # the email guard refused the whole email
        await _finish(uid, day, "failed", reason=str(exc), code=0)
        return "failed"
    await record_sent(uid, findings, day)
    await _finish(uid, day, "sent", email_id=email_id, finding_ids=[f["id"] for f in findings],
                  quiet=len(findings) < QUIET_BELOW)
    await db.users.update_one({"user_id": uid}, {"$set": {"last_digest_at": utcnow()}})
    return "sent"


async def sweep_state() -> tuple[bool, object]:
    """(a sweep is running, when the last completed sweep finished or None)."""
    running = await db.sweeps.find_one({"status": "running"}, {"_id": 1}) is not None
    last = await db.sweeps.find_one({"status": "completed"}, {"_id": 0, "finished_at": 1}, sort=[("finished_at", -1)])
    return running, (last or {}).get("finished_at")


async def send_daily_emails(base: str, day: str | None = None) -> dict:
    """The daily email run (F8.2), started by the email schedule, not by the sweep. It waits while a sweep
    is running or has only just finished, so editors have time to review what it held back (F8.2c); the
    next scheduled run sends instead. Returns the counts, also kept in digest_runs."""
    day = day or today_iso()
    now = utcnow()
    running, finished = await sweep_state()
    if running:
        return {"day": day, "waiting": "a sweep is running"}
    if finished and now - finished < REVIEW_TIME:
        return {"day": day, "waiting": "review time after the sweep"}
    sweep_fresh = bool(finished and now - finished < SWEEP_FRESH)
    if not sweep_fresh:
        await monitoring.no_sweep_alert(day, finished)  # F11.1a: the sweep schedule may have stopped
    counts = Counter()
    stopped = None
    async for member in db.users.find({**IN_ENV, "prefs.email_on": True, "email_consent.given": True,  # F9.1
                                        "email": {"$nin": [None, ""]}}, {"_id": 0}):
        try:
            counts[await send_daily_email(member, base, day, sweep_fresh)] += 1
        except HTTPException as exc:
            counts["failed"] += 1
            stopped = str(exc.detail)
            logger.warning("Daily email run stopped: %s", exc.detail)
            break  # rate limit or billing: the next scheduled run carries on
    summary = {"day": day, **{k: counts.get(k, 0) for k in ("sent", "skipped", "failed", "already")}}
    if stopped:
        summary["stopped"] = stopped
    await db.digest_runs.insert_one({**summary, "at": now, "sweep_fresh": sweep_fresh})
    await monitoring.email_run_alert(summary, now)  # F11.1a
    logger.info("Daily email %s", summary)
    return summary
