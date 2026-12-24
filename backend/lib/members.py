"""Roles, Pro entitlement and the current_member dependency (the app's own sign-in, lib/auth.py)."""

import os
from datetime import datetime, timezone

from fastapi import Depends, HTTPException, Request

from lib.auth import is_local, require_user
from lib.db import db

ROLES = ["admin", "member"]
DEFAULT_ROLE = "member"
RETIRED_ROLES: dict[str, str] = {}
RANK = {r: len(ROLES) - i for i, r in enumerate(ROLES)}
# pending: a renewal charge failed and Razorpay is retrying it (cards and UPI: once a day for 3 days, then halted).
# Pro stays on while it retries; halted ends it (F16.1d).
PRO_STATUSES = ("authenticated", "active", "pending")

# Records made on a developer's computer are kept apart from the live site's.
ENV = "preview" if is_local() else "live"
IN_ENV = {"env": {"$in": [ENV, None]}}


def effective_role(role) -> str:
    role = RETIRED_ROLES.get(role, role)
    return role if role in ROLES else DEFAULT_ROLE


def pro_gate_on() -> bool:
    """F6.2a: the Pro gate is off while the product is free, so anyone can browse published findings without an
    account. Set PRO_GATE=on when the paid plan starts (F16) to bring the gate back."""
    return os.environ.get("PRO_GATE", "off").strip().lower() in ("on", "true", "1", "yes")


def pro_ends_at(member: dict) -> datetime | None:
    """When a cancelled-at-period-end plan stops (F16.1d). Razorpay's subscription.cancelled webhook ends it on time;
    this date ends it even if that webhook is late or lost."""
    ends = (member.get("subscription") or {}).get("ends_at")
    if isinstance(ends, datetime) and ends.tzinfo is None:
        ends = ends.replace(tzinfo=timezone.utc)
    return ends if isinstance(ends, datetime) else None


def is_pro(member: dict) -> bool:
    if (member.get("subscription") or {}).get("status") not in PRO_STATUSES:
        return False
    ends = pro_ends_at(member)
    return ends is None or datetime.now(timezone.utc) < ends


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
    # Admins can always see the live board so they can check their own sweeps. With the gate off, any member passes.
    if not has_pro_access(member):
        raise HTTPException(status_code=402, detail="Pro membership required")
    return member


def has_pro_access(member: dict) -> bool:
    return not pro_gate_on() or is_pro(member) or member["role"] == "admin"


async def board_access(request: Request) -> None:
    """The live board, finding pages and full trends: open to everyone, signed in or not, while the gate is off;
    Pro members and admins only when it is on."""
    if pro_gate_on():
        await require_pro(await current_member(await require_user(request)))
