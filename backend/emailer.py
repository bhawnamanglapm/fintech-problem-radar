"""Sends email through Resend (https://resend.com/docs/api-reference/emails/send-email).

Settings (backend/.env): RESEND_API_KEY and EMAIL_FROM are required to send; EMAIL_REPLY_TO is optional.
Until a sending domain is verified, EMAIL_FROM=onboarding@resend.dev reaches only your own Resend
account's address.
"""

import asyncio
import logging
import os

import httpx
from fastapi import HTTPException

from email_guard import _assert_safe_email

logger = logging.getLogger(__name__)

RESEND_URL = "https://api.resend.com/emails"
USER_AGENT = "fintech-problem-radar"
EMAIL_FROM_NAME = "Fintech Problem Radar"
QUOTA_ERRORS = ("daily_quota_exceeded", "monthly_quota_exceeded")
MAX_RETRY_WAIT = 5.0


def _error(resp: httpx.Response) -> tuple[str, str]:
    try:
        body = resp.json()
    except ValueError:
        body = {}
    if not isinstance(body, dict):
        body = {}
    return str(body.get("name") or ""), str(body.get("message") or resp.text[:200])


def _retry_wait(resp: httpx.Response) -> float:
    try:
        return min(max(float(resp.headers.get("retry-after", "1")), 0.0), MAX_RETRY_WAIT)
    except ValueError:
        return 1.0


async def send_email(*, to: list[str], subject: str, html: str, text: str | None = None,
                     email_headers: dict[str, str] | None = None, idempotency_key: str | None = None) -> str:
    """Send one email; `html` (and the plain `text` version) come from a server-side template (G4).
    Returns Resend's email id."""
    _assert_safe_email(subject, html)
    key = os.environ.get("RESEND_API_KEY", "").strip()
    sender = os.environ.get("EMAIL_FROM", "").strip()
    if not key or not sender:
        raise HTTPException(503, "Email is not configured yet")

    payload: dict = {"from": sender, "to": to, "subject": subject, "html": html}
    if text:
        payload["text"] = text
    if email_headers:  # headers of the email itself, such as List-Unsubscribe (Resend's "headers" field)
        payload["headers"] = email_headers
    reply_to = os.environ.get("EMAIL_REPLY_TO", "").strip()
    if reply_to:
        payload["reply_to"] = reply_to
    headers = {"Authorization": f"Bearer {key}", "User-Agent": USER_AGENT}
    if idempotency_key:
        # Resend keeps the key for 24 hours: a repeat with the same key is not sent twice.
        headers["Idempotency-Key"] = idempotency_key[:256]

    async with httpx.AsyncClient(timeout=30) as client:
        for attempt in range(2):
            try:
                resp = await client.post(RESEND_URL, headers=headers, json=payload)
            except httpx.HTTPError as exc:
                logger.error("Email send failed: %s", type(exc).__name__)
                raise HTTPException(502, "Failed to send email") from exc
            name, message = _error(resp) if resp.status_code >= 400 else ("", "")
            if resp.status_code == 429 and name not in QUOTA_ERRORS and attempt == 0:
                await asyncio.sleep(_retry_wait(resp))  # over the per-second limit: wait once, then retry
                continue
            break

    if resp.status_code == 200:
        return str(resp.json().get("id", ""))
    if resp.status_code == 409 and name == "invalid_idempotent_request":
        # The same key was used before with a different body: this email already went out once.
        logger.warning("Email already sent for this key; not sent again: %s", message)
        return ""
    if resp.status_code == 429:
        if name in QUOTA_ERRORS:
            logger.warning("Email paused: %s: %s", name, message)
            raise HTTPException(503, "Email is temporarily unavailable")
        raise HTTPException(429, "Too many emails, try again in a few minutes")
    if resp.status_code in (401, 403):
        # Bad or inactive key, unverified domain, or the test sender writing to someone other than you.
        logger.error("Email refused by Resend (%s %s): %s", resp.status_code, name, message)
        raise HTTPException(503, "Email is not configured correctly")
    if resp.status_code in (400, 422):
        logger.warning("Email rejected (%s): %s", name, message)
        raise HTTPException(422, "This email could not be sent")
    logger.error("Email send failed: %s %s %s", resp.status_code, name, message)
    raise HTTPException(502, "Failed to send email")
