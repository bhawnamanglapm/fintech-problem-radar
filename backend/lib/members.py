"""Roles, Pro entitlement and the current_member dependency (Clerk identity, app-owned data)."""

import os
import secrets

import requests
from fastapi import Depends, HTTPException
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from starlette.concurrency import run_in_threadpool

from clerk_auth import require_user
from lib.db import db
from models.schemas import CATEGORIES, utcnow

ROLES = ["admin", "member"]
DEFAULT_ROLE = "member"
RETIRED_ROLES: dict[str, str] = {}
RANK = {r: len(ROLES) - i for i, r in enumerate(ROLES)}
PRO_STATUSES = ("authenticated", "active")

ENV = "live" if os.environ.get("CLERK_PUBLISHABLE_KEY", "").startswith("pk_live_") else "preview"
IN_ENV = {"env": {"$in": [ENV, None]}}


def effective_role(role) -> str:
    role = RETIRED_ROLES.get(role, role)
    return role if role in ROLES else DEFAULT_ROLE


def is_pro(member: dict) -> bool:
    return (member.get("subscription") or {}).get("status") in PRO_STATUSES


def _clerk_identity(user_id: str) -> tuple[str, bool]:
    """(primary verified email, is_admin_email) — one Clerk lookup on first sign-in, never per request."""
    admins = {e.strip().lower() for e in os.environ.get("ADMIN_EMAIL", "").split(",") if e.strip()}
    r = requests.get(f"https://api.clerk.com/v1/users/{user_id}", timeout=10,
                     headers={"Authorization": f"Bearer {os.environ['CLERK_SECRET_KEY']}", "User-Agent": "emergent-app"})
    r.raise_for_status()
    data = r.json()
    emails = data.get("email_addresses") or []
    primary = next((e for e in emails if e.get("id") == data.get("primary_email_address_id")), emails[0] if emails else None)
    email = (primary or {}).get("email_address", "")
    admin = any(e["email_address"].lower() in admins and (e.get("verification") or {}).get("status") == "verified" for e in emails)
    return email, admin


async def current_member(user: dict = Depends(require_user)) -> dict:
    uid = user["user_id"]
    member = await db.users.find_one({"user_id": uid}, {"_id": 0})
    if member is None or not member.get("role") or not member.get("email"):
        email, admin = await run_in_threadpool(_clerk_identity, uid)
        role = "admin" if admin else DEFAULT_ROLE
        await db.users.update_one({"user_id": uid, "role": {"$in": [None, ""]}}, {"$set": {"role": role}})
        await db.users.update_one({"user_id": uid, "email": {"$in": [None, ""]}}, {"$set": {"email": email}})
        try:
            member = await db.users.find_one_and_update(
                {"user_id": uid},
                {"$setOnInsert": {"user_id": uid, "role": role, "email": email, "created_at": utcnow(),
                                  "unsub_token": secrets.token_urlsafe(24),
                                  "prefs": {"digest_per_day": 1, "categories": list(CATEGORIES), "email_on": True}}},
                upsert=True, projection={"_id": 0}, return_document=ReturnDocument.AFTER)
        except DuplicateKeyError:
            member = await db.users.find_one({"user_id": uid}, {"_id": 0})
    if member.get("env") != ENV:
        await db.users.update_one({"user_id": uid}, {"$set": {"env": ENV}})
    return {**member, "env": ENV, "role": effective_role(member.get("role"))}


def require_role(*roles: str):
    async def check(member: dict = Depends(current_member)) -> dict:
        if member["role"] not in roles:
            raise HTTPException(status_code=403, detail="Not allowed")
        return member
    return check


async def require_pro(member: dict = Depends(current_member)) -> dict:
    # Admins can always see the live board so they can check their own sweeps.
    if not (is_pro(member) or member["role"] == "admin"):
        raise HTTPException(status_code=402, detail="Pro membership required")
    return member


def has_pro_access(member: dict) -> bool:
    return is_pro(member) or member["role"] == "admin"
