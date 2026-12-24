"""Approving findings from an email. After a research batch adds findings, each admin gets one email listing what
waits for review, with an Approve and a Reject link per finding, so nobody has to sign in on a phone.

- A link opens a page that asks to confirm. Mail scanners open every link, so opening one changes nothing.
- A link is a random token for one admin and one finding. Only its hash is stored, it stops working after LINK_DAYS,
  and it can only decide a finding that is still pending, so it works once. It stops working if the person is no
  longer an admin.
- The token sits after the # in the address, which browsers never send to a server, so it stays out of the logs."""

import logging
import secrets
from datetime import timedelta
from html import escape

from fastapi import HTTPException

from email_guard import _assert_safe_email
from emailer import EMAIL_FROM_NAME, send_email
from lib.auth import admin_emails, token_hash
from lib.db import db
from lib.digest import CATEGORY_LABELS, FONT, INK, LINK, MUTED, RULE, _anchor, _cut, _https_ok
from lib.members import effective_role
from models.schemas import utcnow
from lib.push import push_new_findings
from research import queue_findings

logger = logging.getLogger(__name__)

LINK_DAYS = 7
MAX_IN_EMAIL = 20    # Gmail cuts off very long emails; the rest are counted, with a link to the review page
SUMMARY_CHARS = 600  # long enough to compare with the source before deciding
IDEA_CHARS = 200


async def new_link(base: str, finding_id: str, user_id: str) -> str:
    """The address both buttons share, without the choice."""
    token = secrets.token_urlsafe(32)
    await db.review_links.insert_one({"token_hash": token_hash(token), "finding_id": finding_id, "user_id": user_id,
                                      "expires_at": utcnow() + timedelta(days=LINK_DAYS)})
    return f"{base}/review-link#t={token}"


async def link_holder(token: str) -> tuple[str, dict] | None:
    """(finding id, admin) for a link that still works, or None."""
    link = await db.review_links.find_one({"token_hash": token_hash(token), "expires_at": {"$gt": utcnow()}})
    admin = link and await db.users.find_one({"user_id": link["user_id"]}, {"_id": 0})
    if not admin or effective_role(admin.get("role")) != "admin":
        return None
    return link["finding_id"], admin


# ---------- the email ----------

def _button(href: str, label: str, colour: str) -> str:
    return (f'<a href="{escape(href)}" style="{FONT};display:inline-block;background:{colour};color:#ffffff;'
            f'font-size:15px;font-weight:bold;text-decoration:none;padding:12px 22px;border-radius:6px;'
            f'margin:12px 10px 0 0">{label}</a>')


def _meta(f: dict) -> str:
    return " · ".join(x for x in (CATEGORY_LABELS.get(f["category"], ""), f.get("market") or "",
                                  f"severity {int(f['severity'])}/5", f.get("published_date") or "") if x)


VERDICTS = {"safe": ("Checked against the source: safe to approve", "#047857"),
            "fix": ("Needs a fix before approving", "#b45309"),
            "reject": ("The source does not support this", "#b91c1c")}


def verdict_line(f: dict) -> tuple[str, str]:
    """(text, colour) for Claude's comparison with the source page. Without one, the editor compares it."""
    review = f.get("source_review")
    if not review:
        return "Not compared with the source yet", MUTED
    text, colour = VERDICTS[review["verdict"]]
    return text + (f". {review['note']}" if review.get("note") else ""), colour


def _item_html(f: dict, link: str) -> str:
    verdict, colour = verdict_line(f)
    name = f.get("source_name") or "the source"
    source = _anchor(f["source_url"], f"Read the source: {name}", "Read the source") \
        if _https_ok(f.get("source_url", "")) else escape(name)
    idea = (f'<p style="{FONT};font-size:14px;line-height:1.5;color:{INK};margin:8px 0 0"><strong>Product idea:'
            f'</strong> {escape(_cut(f["product_idea"], IDEA_CHARS))}</p>' if f.get("product_idea") else "")
    return (f'<tr><td style="padding:18px 0;border-bottom:1px solid {RULE}">'
            f'<p style="{FONT};font-size:12px;color:{MUTED};margin:0">{escape(_meta(f))}</p>'
            f'<p style="{FONT};font-size:16px;font-weight:bold;line-height:1.35;color:{INK};margin:4px 0 0">'
            f'{escape(f["title"])}</p>'
            f'<p style="{FONT};font-size:14px;line-height:1.5;color:{INK};margin:6px 0 0">'
            f'{escape(_cut(f.get("summary", ""), SUMMARY_CHARS))}</p>{idea}'
            f'<p style="{FONT};font-size:13px;font-weight:bold;line-height:1.5;color:{colour};margin:8px 0 0">'
            f'{escape(verdict)}</p>'
            f'<p style="{FONT};font-size:14px;margin:8px 0 0">{source}</p>'
            f'{_button(link + "&v=approve", "Approve", "#047857")}{_button(link + "&v=reject", "Reject", "#b91c1c")}'
            '</td></tr>')


def _item_text(f: dict, link: str) -> str:
    return "\n".join([_meta(f), f["title"], _cut(f.get("summary", ""), SUMMARY_CHARS),
                      verdict_line(f)[0], f"Source: {f.get('source_url') or ''}",
                      f"Approve: {link}&v=approve", f"Reject: {link}&v=reject"])


def render(items: list[tuple[dict, str]], waiting: int, base: str) -> tuple[str, str, str]:
    """(subject, html, text). `waiting` counts everything pending, including what is not in this email."""
    subject = f"{EMAIL_FROM_NAME}: {waiting} finding{'' if waiting == 1 else 's'} to review"
    lead = ("Open the source and compare it with the summary before you approve. Each button opens a page that asks "
            "you to confirm.")
    more = waiting - len(items)
    more_line = f"{more} more wait on the review page." if more else ""
    note = (f"The buttons work without signing in, for {LINK_DAYS} days. Don't forward this email: anyone who has it "
            "can use them.")
    page = f"{base}/admin/review"
    html = ('<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f1f5f9"><tr>'
            '<td align="center" style="padding:24px 12px"><table role="presentation" width="100%" cellpadding="0" '
            'cellspacing="0" style="max-width:600px;background:#ffffff;border:1px solid #e2e8f0;border-radius:8px">'
            f'<tr><td style="padding:24px"><p style="{FONT};font-size:20px;font-weight:bold;color:{INK};margin:0">'
            f'{waiting} finding{"" if waiting == 1 else "s"} to review</p>'
            f'<p style="{FONT};font-size:14px;line-height:1.5;color:{MUTED};margin:8px 0 0">{escape(lead)}</p>'
            '<table role="presentation" width="100%" cellpadding="0" cellspacing="0">'
            + "".join(_item_html(f, link) for f, link in items) +
            f'</table><p style="{FONT};font-size:13px;line-height:1.5;color:{MUTED};margin:16px 0 0">'
            f'{escape(more_line)} <a href="{escape(page)}" style="color:{LINK}">Open the review page</a><br>'
            f'{escape(note)}</p></td></tr></table></td></tr></table>')
    text = "\n\n".join([subject, lead, *(_item_text(f, link) for f, link in items),
                        f"{more_line} Review page: {page}".strip(), note])
    return subject, html, text


def _fits(f: dict, base: str) -> bool:
    """One finding whose text the email guard refuses must not stop the whole email; it still counts as waiting."""
    try:
        _assert_safe_email("", _item_html(f, f"{base}/review-link#t=x"))
        return True
    except ValueError as exc:
        logger.warning("Finding %s left out of the review email: %s", f.get("id"), exc)
        return False


async def send_review_email(base: str, run_key: str) -> int:
    """Email every admin the findings that wait for review, newest first. Returns how many emails went out."""
    if not base.startswith("https://"):  # the email guard allows only https links
        logger.info("Review email not sent: APP_URL is not an https address")
        return 0
    pending = await db.findings.find({"is_demo": False, "status": "pending"}, {"_id": 0}) \
        .sort("found_at", -1).limit(200).to_list(200)
    shown = [f for f in pending if _fits(f, base)][:MAX_IN_EMAIL]
    if not shown:
        return 0
    sent = 0
    admins = await db.users.find({"email": {"$in": sorted(admin_emails())}}, {"_id": 0}).to_list(20)
    for admin in admins:
        if effective_role(admin.get("role")) != "admin":
            continue
        items = [(f, await new_link(base, f["id"], admin["user_id"])) for f in shown]
        subject, html, text = render(items, len(pending), base)
        try:
            await send_email(to=[admin["email"]], subject=subject, html=html, text=text,
                             idempotency_key=f"review-{run_key}-{admin['user_id']}")
            sent += 1
        except HTTPException as exc:
            logger.error("Review email not sent: %s", exc.detail)
    return sent


async def queue_and_email(items: list, batch_id: str, base: str, run_key: str) -> None:
    """What /cron/findings runs in the background: save the batch, then ask for approval if it added anything."""
    started = utcnow()
    if not await queue_findings(items, batch_id):
        return
    try:
        await send_review_email(base, run_key)
    finally:  # an email problem must not stop the notifications
        new = await db.findings.find({"is_demo": False, "status": "pending", "sweep_id": batch_id,
                                      "found_at": {"$gte": started}}, {"_id": 0}).sort("severity", -1).to_list(50)
        await push_new_findings(new, base)
