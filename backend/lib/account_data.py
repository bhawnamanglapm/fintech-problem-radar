"""Deleting an account (F9.3): everything stored about the person goes, or loses its link to them.

Deleted: the account itself (email, password hash, preferences, consent history), sign-in sessions on every
device, unused sign-in links, links in review emails, devices with notifications, sign-in rate-limit counters keyed by their email or account, saved views and their
alerts, saved findings, the
records of which findings each daily email held, their "useful" votes and the events tied to their account.
Kept, without the person: "Report an error" messages they sent (the email and account are removed; the message
is about a public finding) and the editors' change history (an editor's name becomes "deleted account").
Kept as they are: payment records (plan, status and Razorpay ids, with the account id but no email), which may
have to be kept for accounting. Deletion is refused while a paid plan can still renew, so nobody is charged for
an account that no longer exists.
"""
import re

from lib.db import db

GONE = "deleted account"
# Razorpay subscription states that can still charge: cancel first. created = checkout opened, never paid.
CAN_RENEW = {"authenticated", "active", "pending", "halted", "paused"}


def plan_can_renew(member: dict) -> bool:
    sub = member.get("subscription") or {}
    # Cancelled at the end of the paid period (F16.1d): it runs out without charging again.
    return sub.get("status") in CAN_RENEW and not sub.get("ends_at")


async def delete_member(member: dict) -> dict[str, int]:
    """Remove the member's data. Returns how many rows went from each place, for the log and tests."""
    uid, email = member["user_id"], member.get("email") or ""
    who = [x for x in (uid, email) if x]
    counts = {
        "sessions": (await db.sessions.delete_many({"user_id": uid})).deleted_count,
        "login_tokens": (await db.login_tokens.delete_many({"email": email})).deleted_count if email else 0,
        "review_links": (await db.review_links.delete_many({"user_id": uid})).deleted_count,
        "push_subscriptions": (await db.push_subscriptions.delete_many({"user_id": uid})).deleted_count,
        "saved_views": (await db.saved_views.delete_many({"user_id": uid})).deleted_count,
        "saved_findings": (await db.saved_findings.delete_many({"user_id": uid})).deleted_count,
        "sent_findings": (await db.sent_findings.delete_many({"user_id": uid})).deleted_count,
        "digest_sends": (await db.digest_sends.delete_many({"user_id": uid})).deleted_count,
        "votes": (await db.votes.delete_many({"user_id": uid})).deleted_count,
        "events": (await db.events.delete_many({"user_id": uid})).deleted_count,
    }
    keys = [f"pw-set:{uid}"] + ([f"link-email:{email}", f"pw-email:{email}"] if email else [])
    counts["auth_hits"] = (await db.auth_hits.delete_many(
        {"id": {"$regex": "^(" + "|".join(re.escape(k) for k in keys) + "):\\d+$"}})).deleted_count
    reports = [{"user_id": uid}] + ([{"email": email}] if email else [])
    counts["error_reports"] = (await db.error_reports.update_many(
        {"$or": reports}, {"$set": {"email": None, "user_id": None}})).modified_count
    await db.error_reports.update_many({"resolved_by": {"$in": who}}, {"$set": {"resolved_by": GONE}})
    counts["finding_reviews"] = (await db.finding_reviews.update_many(
        {"by": {"$in": who}}, {"$set": {"by": GONE}})).modified_count
    counts["users"] = (await db.users.delete_one({"user_id": uid})).deleted_count
    return counts
