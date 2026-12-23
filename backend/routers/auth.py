"""Sign-in routes (F1.6), under /api/auth: emailed link, password, session and sign-out.

Sign-up and sign-in by link are the same: the first verified link for an email creates the account, so every
account has a verified email. A password can only be set once signed in.
"""

import logging
import os
from html import escape

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from emailer import EMAIL_FROM_NAME, send_email
from lib import auth
from lib.db import db
from lib.members import current_member
from models.schemas import AuthSession, LinkIn, PasswordSetIn, PasswordSignInIn, VerifyIn

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth")

CHECK_EMAIL = {"ok": True, "message": "If that address can receive email, a sign-in link is on its way."}


def google_enabled() -> bool:
    return bool(os.environ.get("GOOGLE_CLIENT_ID") and os.environ.get("GOOGLE_CLIENT_SECRET"))


def render_link_email(link: str) -> str:
    l = escape(link)
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#0b0f17">'
        '<tr><td style="padding:28px;font-family:Arial,sans-serif;color:#e2e8f0">'
        f'<p style="font-size:12px;letter-spacing:2px;color:#10b981;margin:0">{escape(EMAIL_FROM_NAME.upper())}</p>'
        '<h1 style="font-size:22px;color:#f8fafc;margin:8px 0 14px">Your sign-in link</h1>'
        f'<p style="font-size:14px;line-height:1.6">Open this link to sign in. It works once, for {auth.LINK_MINUTES} minutes.</p>'
        f'<p style="font-size:16px;margin:20px 0"><a href="{l}" style="color:#38bdf8;font-weight:bold">Sign in</a></p>'
        '<p style="font-size:12px;color:#64748b;margin-top:24px">If you didn\'t ask to sign in, ignore this email: '
        'nothing happens without the link.</p>'
        '</td></tr></table>')


@router.post("/link")
async def send_link(body: LinkIn, request: Request):
    auth.check_origin(request)
    email = auth.normalise_email(body.email)
    await auth.rate_limit(f"link-ip:{auth.client_ip(request)}", 20, 3600)
    await auth.rate_limit(f"link-email:{email}", 5, 3600)
    token = await auth.create_login_token(email)
    link = f"{auth.app_url()}/auth/verify?token={token}"
    if auth.is_local():
        # Local only: email can't carry an http://localhost link, so the link is printed for the developer.
        logger.warning("Sign-in link for %s (local only, valid %d min): %s", email, auth.LINK_MINUTES, link)
    try:
        await send_email(to=[email], subject=f"Sign in to {EMAIL_FROM_NAME}", html=render_link_email(link))
    except (HTTPException, ValueError) as exc:
        if not auth.is_local():
            logger.error("Sign-in link not sent: %s", getattr(exc, "detail", exc))
            raise HTTPException(503, "Email sign-in isn't available right now. Try again later.")
    return CHECK_EMAIL


@router.post("/verify")
async def verify_link(body: VerifyIn, request: Request, response: Response):
    auth.check_origin(request)
    await auth.rate_limit(f"verify-ip:{auth.client_ip(request)}", 30, 900)
    email = await auth.use_login_token(body.token)
    if not email:
        raise HTTPException(400, "This sign-in link has expired or was already used. Ask for a new one.")
    user = await auth.upsert_user(email)
    await auth.start_session(response, user["user_id"])
    return {"ok": True}


@router.post("/password")
async def password_sign_in(body: PasswordSignInIn, request: Request, response: Response):
    auth.check_origin(request)
    email = auth.normalise_email(body.email)
    await auth.rate_limit(f"pw-ip:{auth.client_ip(request)}", 30, 900)
    await auth.rate_limit(f"pw-email:{email}", 10, 900)
    user = await db.users.find_one({"email": email}, {"_id": 0, "user_id": 1, "password_hash": 1})
    ok = await auth.check_password(body.password, (user or {}).get("password_hash"))
    if not ok:
        raise HTTPException(401, "That email and password don't match. You can sign in with an emailed link instead.")
    await auth.start_session(response, user["user_id"])
    return {"ok": True}


@router.put("/password")
async def set_password(body: PasswordSetIn, request: Request, member: dict = Depends(current_member)):
    auth.check_origin(request)
    auth.check_password_rules(body.password)
    await auth.rate_limit(f"pw-set:{member['user_id']}", 10, 3600)
    await db.users.update_one({"user_id": member["user_id"]},
                              {"$set": {"password_hash": await auth.hash_password(body.password)}})
    # A new password signs out every other browser; this one stays signed in.
    current = auth.token_hash(request.cookies.get(auth.SESSION_COOKIE, ""))
    await db.sessions.delete_many({"user_id": member["user_id"], "token_hash": {"$ne": current}})
    return {"ok": True}


@router.get("/session", response_model=AuthSession)
async def session(request: Request):
    user_id = await auth.session_user_id(request)
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0, "email": 1}) if user_id else None
    return AuthSession(signed_in=bool(user), email=(user or {}).get("email"), google_enabled=google_enabled())


@router.post("/logout")
async def logout(request: Request, response: Response):
    auth.check_origin(request)
    await auth.end_session(request, response)
    return {"ok": True}
