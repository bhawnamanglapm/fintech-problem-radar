"""The app's own sign-in (F1.6): database sessions, one-time sign-in links, passwords and rate limits.

The browser holds a random session token in an httpOnly cookie; the database keeps only its SHA-256, so a leaked
database can't be replayed as cookies. Sign-in links and Google states are single use and expire on their own
(TTL indexes in lib/db.py). Nothing here logs a token or a password.
"""

import base64
import hashlib
import hmac
import os
import secrets
import uuid
from datetime import timedelta
from urllib.parse import urlsplit

from fastapi import HTTPException, Request, Response
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from starlette.concurrency import run_in_threadpool

from lib.db import db
from models.schemas import Prefs, utcnow

SESSION_COOKIE = "radar_session"
SESSION_DAYS = 30
LINK_MINUTES = 15
OAUTH_MINUTES = 10
MIN_PASSWORD, MAX_PASSWORD = 10, 128

# scrypt at n=2**15, r=8 (OWASP's 32 MiB setting); each stored hash carries its own settings so they can be raised later.
_SCRYPT = {"n": 2 ** 15, "r": 8, "p": 1}
_SCRYPT_MAXMEM = 64 * 1024 * 1024


def app_url() -> str:
    return os.environ.get("APP_URL", "").rstrip("/")


def is_local() -> bool:
    return urlsplit(app_url()).hostname in ("localhost", "127.0.0.1")


def _secure_cookies() -> bool:
    return app_url().startswith("https://")


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def normalise_email(email: str) -> str:
    return email.strip().lower()


def admin_emails() -> set[str]:
    return {normalise_email(e) for e in os.environ.get("ADMIN_EMAIL", "").split(",") if e.strip()}


def client_ip(request: Request) -> str:
    """The visitor's address, for request limits. Render puts Cloudflare in front of every web service, and Cloudflare
    sets CF-Connecting-IP itself. The first X-Forwarded-For entry can be sent by the visitor, so it is only the
    fallback, for running without Cloudflare (local use and tests)."""
    cloudflare = request.headers.get("cf-connecting-ip", "").strip()
    if cloudflare:
        return cloudflare
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else ""


# ---------- request checks ----------

def check_origin(request: Request) -> None:
    """Refuse a state-changing request sent from another site. Requests with no Origin (curl, tests) pass;
    browsers always send one on a cross-site POST, PUT or DELETE."""
    origin = request.headers.get("origin")
    if not origin or not app_url():
        return
    want = urlsplit(app_url())
    got = urlsplit(origin)
    if (got.scheme, got.netloc) != (want.scheme, want.netloc):
        raise HTTPException(403, "This request came from another site")


async def rate_limit(key: str, limit: int, window_seconds: int) -> None:
    """Fixed-window counter in MongoDB: raise 429 once `key` is used more than `limit` times in the window."""
    now = utcnow()
    window = int(now.timestamp()) // window_seconds
    doc = await db.auth_hits.find_one_and_update(
        {"id": f"{key}:{window}"},
        {"$inc": {"count": 1},
         "$setOnInsert": {"expires_at": now + timedelta(seconds=window_seconds)}},
        upsert=True, return_document=ReturnDocument.AFTER)
    if doc["count"] > limit:
        raise HTTPException(429, "Too many attempts. Wait a few minutes and try again.")


# ---------- passwords ----------

def _b64(b: bytes) -> str:
    return base64.b64encode(b).decode()


def _hash_password_sync(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=n, r=r, p=p, maxmem=_SCRYPT_MAXMEM, dklen=32)


async def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = await run_in_threadpool(_hash_password_sync, password, salt, _SCRYPT["n"], _SCRYPT["r"], _SCRYPT["p"])
    return f"scrypt${_SCRYPT['n']}${_SCRYPT['r']}${_SCRYPT['p']}${_b64(salt)}${_b64(digest)}"


# A real hash of a random password: checked when an account has no password, so the reply takes as long either way.
_DUMMY_HASH = "scrypt$32768$8$1$" + _b64(b"0" * 16) + "$" + _b64(b"1" * 32)


async def check_password(password: str, stored: str | None) -> bool:
    try:
        _, n, r, p, salt, digest = (stored or _DUMMY_HASH).split("$")
        got = await run_in_threadpool(_hash_password_sync, password, base64.b64decode(salt), int(n), int(r), int(p))
    except (ValueError, TypeError):
        return False
    return stored is not None and hmac.compare_digest(got, base64.b64decode(digest))


def check_password_rules(password: str) -> None:
    if not MIN_PASSWORD <= len(password) <= MAX_PASSWORD:
        raise HTTPException(422, f"Use {MIN_PASSWORD} to {MAX_PASSWORD} characters")


# ---------- users ----------

async def upsert_user(email: str) -> dict:
    """The account for a verified email: created on first sign-in. ADMIN_EMAIL addresses get the admin role.
    The returned dict has new_account=True (not stored) when this sign-in created the account (F10.2)."""
    email = normalise_email(email)
    admin = email in admin_emails()
    new = False
    try:
        before = await db.users.find_one_and_update(
            {"email": email},
            {"$setOnInsert": {"user_id": uuid.uuid4().hex, "email": email, "role": "admin" if admin else "member",
                              "created_at": utcnow(), "unsub_token": secrets.token_urlsafe(24),
                              "prefs": Prefs().model_dump()}},
            upsert=True, projection={"_id": 0}, return_document=ReturnDocument.BEFORE)
        new = before is None
    except DuplicateKeyError:  # two first sign-ins at once: the other one created it
        pass
    user = await db.users.find_one({"email": email}, {"_id": 0})
    if admin and user.get("role") != "admin":
        await db.users.update_one({"user_id": user["user_id"]}, {"$set": {"role": "admin"}})
        user["role"] = "admin"
    return {**user, "new_account": new}


# ---------- sign-in links ----------

async def create_login_token(email: str) -> str:
    token = secrets.token_urlsafe(32)
    await db.login_tokens.insert_one({"token_hash": token_hash(token), "email": normalise_email(email),
                                      "expires_at": utcnow() + timedelta(minutes=LINK_MINUTES)})
    return token


async def use_login_token(token: str) -> str | None:
    """The email a valid, unused, unexpired link was sent to; the link can't be used again."""
    doc = await db.login_tokens.find_one_and_delete({"token_hash": token_hash(token), "expires_at": {"$gt": utcnow()}})
    return doc["email"] if doc else None


# ---------- sessions ----------

async def start_session(response: Response, user_id: str) -> None:
    token = secrets.token_urlsafe(32)
    now = utcnow()
    await db.sessions.insert_one({"token_hash": token_hash(token), "user_id": user_id, "created_at": now,
                                  "expires_at": now + timedelta(days=SESSION_DAYS)})
    response.set_cookie(SESSION_COOKIE, token, max_age=SESSION_DAYS * 24 * 3600, httponly=True,
                        samesite="lax", secure=_secure_cookies(), path="/")


async def end_session(request: Request, response: Response) -> None:
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        await db.sessions.delete_one({"token_hash": token_hash(token)})
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, samesite="lax", secure=_secure_cookies())


async def end_all_sessions(user_id: str) -> None:
    await db.sessions.delete_many({"user_id": user_id})


async def session_user_id(request: Request) -> str | None:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    doc = await db.sessions.find_one({"token_hash": token_hash(token), "expires_at": {"$gt": utcnow()}},
                                     {"_id": 0, "user_id": 1})
    return doc["user_id"] if doc else None


async def require_user(request: Request) -> dict:
    """FastAPI dependency: the signed-in user from the session cookie, or 401."""
    user_id = await session_user_id(request)
    if not user_id:
        raise HTTPException(401, "Not signed in")
    return {"user_id": user_id}
