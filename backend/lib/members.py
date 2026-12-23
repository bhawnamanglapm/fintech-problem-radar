"""Roles, Pro entitlement and the current_member dependency (the app's own sign-in, lib/auth.py)."""

from fastapi import Depends, HTTPException

from lib.auth import is_local, require_user
from lib.db import db

ROLES = ["admin", "member"]
DEFAULT_ROLE = "member"
RETIRED_ROLES: dict[str, str] = {}
RANK = {r: len(ROLES) - i for i, r in enumerate(ROLES)}
PRO_STATUSES = ("authenticated", "active")

# Records made on a developer's computer are kept apart from the live site's, as Clerk's test and live keys did.
ENV = "preview" if is_local() else "live"
IN_ENV = {"env": {"$in": [ENV, None]}}


def effective_role(role) -> str:
    role = RETIRED_ROLES.get(role, role)
    return role if role in ROLES else DEFAULT_ROLE


def is_pro(member: dict) -> bool:
    return (member.get("subscription") or {}).get("status") in PRO_STATUSES


async def current_member(user: dict = Depends(require_user)) -> dict:
    uid = user["user_id"]
    member = await db.users.find_one({"user_id": uid}, {"_id": 0, "password_hash": 0})
    if member is None:  # the account was deleted while this browser was still signed in
        raise HTTPException(status_code=401, detail="Not signed in")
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
