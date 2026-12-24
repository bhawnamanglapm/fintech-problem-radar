"""Phone notifications for editors: one per new finding, with Approve and Reject on the notification.

An admin turns them on from the admin page, per phone or computer. Each notification carries the same kind of link
token as the review email (lib/approval.py), encrypted for that one browser. Pressing Approve or Reject on it decides
straight away: unlike a link in an email, nothing presses it by itself. Tapping the notification opens the confirm
page instead, which is also what iPhones do, because they show no buttons.

Push services ask for a signing key. It is derived from WEBHOOK_CRON_SECRET, so there is no extra key to set up;
changing that secret means turning notifications on again on each phone."""

import base64
import hashlib
import hmac
import json
import logging
import os
from urllib.parse import urlparse

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from pywebpush import WebPushException, webpush
from starlette.concurrency import run_in_threadpool

from lib.db import db
from lib.dates import today_iso
from lib.members import effective_role

logger = logging.getLogger(__name__)

MAX_PUSHES = 8            # one notification per finding; more than this would flood the phone
DEVICES_PER_ADMIN = 10
KEEP_SECONDS = 12 * 3600  # a phone that is off gets it when it comes back, within this time
_P256_ORDER = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
# The push services browsers use. The server posts to the address a browser gives, so nothing else is accepted.
_SERVICES = ("fcm.googleapis.com", "push.services.mozilla.com", "push.apple.com", "notify.windows.com")


def service_ok(endpoint: str) -> bool:
    try:
        url = urlparse(endpoint)
        host, port = url.hostname or "", url.port
    except ValueError:
        return False
    return (url.scheme == "https" and url.username is None and port in (None, 443)
            and any(host == s or host.endswith("." + s) for s in _SERVICES))


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _private_number() -> int | None:
    secret = os.environ.get("WEBHOOK_CRON_SECRET", "").strip()
    if not secret:
        return None
    raw = hmac.new(secret.encode(), b"fintech-radar web push signing key v1", hashlib.sha256).digest()
    return int.from_bytes(raw, "big") % (_P256_ORDER - 1) + 1


def public_key() -> str | None:
    """What the browser needs to subscribe; None when notifications can't be used here."""
    number = _private_number()
    if number is None:
        return None
    point = ec.derive_private_key(number, ec.SECP256R1()).public_key()
    return _b64(point.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint))


def _send(sub: dict, payload: dict, base: str) -> int:
    """Post one notification. Returns the push service's status, or 0 when it could not be reached."""
    number = _private_number()
    if number is None or not service_ok(sub["endpoint"]):
        return 0
    try:
        resp = webpush({"endpoint": sub["endpoint"], "keys": sub["keys"]}, json.dumps(payload),
                       vapid_private_key=_b64(number.to_bytes(32, "big")), vapid_claims={"sub": base},
                       ttl=KEEP_SECONDS, timeout=15)
        return resp.status_code
    except WebPushException as exc:
        return exc.response.status_code if exc.response is not None else 0
    except Exception as exc:  # noqa: BLE001 - a damaged subscription or the network must not stop the others
        logger.warning("Push not sent: %s", type(exc).__name__)
        return 0


async def notify(user_id: str, payload: dict, base: str) -> int:
    """Send to every device this person turned on. Returns how many accepted it."""
    sent = 0
    for sub in await db.push_subscriptions.find({"user_id": user_id}, {"_id": 0}).to_list(DEVICES_PER_ADMIN):
        status = await run_in_threadpool(_send, sub, payload, base)
        if status in (404, 410):  # the browser unsubscribed or was removed
            await db.push_subscriptions.delete_one({"endpoint": sub["endpoint"]})
        elif 200 <= status < 300:
            sent += 1
        else:
            logger.warning("Push service answered %s", status)
    return sent


async def push_new_findings(findings: list[dict], base: str) -> int:
    """One notification per finding to each admin who turned them on. Returns how many were accepted."""
    from lib.approval import new_link, verdict_line  # here, not at the top: approval imports this file
    if not findings or not base.startswith("https://"):
        return 0
    sent = 0
    for user_id in await db.push_subscriptions.distinct("user_id"):
        admin = await db.users.find_one({"user_id": user_id}, {"_id": 0, "role": 1})
        if not admin or effective_role(admin.get("role")) != "admin":
            continue
        for f in findings[:MAX_PUSHES]:
            link = await new_link(base, f["id"], user_id)
            meta = " · ".join(x for x in (f.get("market"), f"severity {f['severity']}/5", f.get("source_name")) if x)
            sent += await notify(user_id, {"title": f["title"], "body": f"{verdict_line(f)[0][:120]}\n{meta}\n{f.get('summary', '')[:300]}",
                                           "token": link.split("#t=")[1], "tag": f"review-{f['id']}"}, base)
        rest = len(findings) - MAX_PUSHES
        if rest > 0:
            sent += await notify(user_id, {"title": f"{rest} more findings to review", "body": "They are in today's email.",
                                           "tag": f"review-more-{today_iso()}"}, base)
    return sent
