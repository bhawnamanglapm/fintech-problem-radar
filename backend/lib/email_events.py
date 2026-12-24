"""Resend's delivery events (F8.3b): stop emailing an address that bounces or marks the email as spam.

Resend signs each webhook the Svix way (resend.com/docs/dashboard/webhooks/verify-webhooks-requests;
docs.svix.com/receiving/verifying-payloads/how-manual): an HMAC-SHA256 of "<svix-id>.<svix-timestamp>.<raw body>",
keyed with the base64-decoded part of the secret after "whsec_", sent base64-encoded in svix-signature as
space-separated "v1,<signature>" entries.
"""

import base64
import binascii
import hashlib
import hmac
import logging
import time

from lib.db import db
from models.schemas import utcnow

logger = logging.getLogger(__name__)

TOLERANCE_SECONDS = 300  # our choice; Svix leaves the tolerance to the receiver


def signature_ok(secret: str, msg_id: str, timestamp: str, signatures: str, body: bytes,
                 now: float | None = None) -> bool:
    if not secret.startswith("whsec_") or not msg_id or not signatures:
        return False
    try:
        key = base64.b64decode(secret.split("_", 1)[1])
        sent_at = int(timestamp)
    except (binascii.Error, ValueError):
        return False
    if abs((time.time() if now is None else now) - sent_at) > TOLERANCE_SECONDS:
        return False
    signed = f"{msg_id}.{timestamp}.".encode() + body
    expected = base64.b64encode(hmac.new(key, signed, hashlib.sha256).digest()).decode()
    for entry in signatures.split():
        version, _, sig = entry.partition(",")
        if version == "v1" and hmac.compare_digest(sig, expected):
            return True
    return False


def block_reason(event: dict) -> str | None:
    """Why this event should stop email to its addresses, or None. A temporary bounce is left alone: the
    next day's email simply tries again."""
    kind = event.get("type")
    data = event.get("data") or {}
    if kind == "email.bounced" and (data.get("bounce") or {}).get("type") == "Permanent":
        return "bounced"
    if kind == "email.complained":
        return "marked as spam"
    return None


async def block_addresses(addresses: list, reason: str) -> int:
    """Stops the daily email to these addresses. The person can turn it back on from their account page."""
    emails = [a.strip().lower() for a in addresses if isinstance(a, str) and a.strip()]
    if not emails:
        return 0
    res = await db.users.update_many({"email": {"$in": emails}},
                                     {"$set": {"prefs.email_on": False,
                                               "email_blocked": {"reason": reason, "at": utcnow()}}})
    if res.modified_count:
        logger.warning("Email stopped for %s address(es): %s", res.modified_count, reason)
    return res.modified_count
