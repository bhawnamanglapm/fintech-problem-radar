"""Pro subscriptions on the owner's Razorpay account (REST API over httpx).

How Pro behaves (F16.1, docs/payments.md):
- Prices come from lib/plans.py (server settings, ₹1 by default); the browser only says "monthly" or "yearly".
- Cancelling a running plan stops renewals and keeps Pro until the end of the period already paid for
  (Razorpay's cancel_at_cycle_end). Before the first cycle has started, or when a renewal has failed, it stops now.
- Razorpay may send a webhook twice or out of order, so events are de-duplicated by event id, and a cancelled,
  completed or expired subscription is never switched back on by a late event.
- Refunds are made in Razorpay's dashboard. They are logged here but do not change Pro: Razorpay's docs do not say a
  refund cancels a subscription, so cancel it too if access should end."""

import hashlib
import hmac
import json
import logging
import os
from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from pymongo.errors import DuplicateKeyError

from lib.db import db
from lib.members import current_member, pro_ends_at
from lib.plans import all_plans, plan
from models.schemas import PlanOut, PlansOut, StatusOut, SubscribeIn, SubscribeOut, VerifyIn, utcnow

logger = logging.getLogger(__name__)
router = APIRouter()
RZP = "https://api.razorpay.com/v1"
STATUS_BY_EVENT = {
    "subscription.authenticated": "authenticated", "subscription.activated": "active",
    "subscription.charged": "active", "subscription.resumed": "active",
    "subscription.pending": "pending", "subscription.halted": "halted", "subscription.paused": "paused",
    "subscription.cancelled": "cancelled", "subscription.completed": "completed",
}
FINAL = {"cancelled", "completed", "expired"}
# States in which Razorpay can still charge, so a second subscription must not be started.
OPEN = {"authenticated", "active", "pending", "halted", "paused"}


def _keys() -> tuple[str, str]:
    key_id, secret = os.environ.get("RAZORPAY_KEY_ID", ""), os.environ.get("RAZORPAY_KEY_SECRET", "")
    if not key_id or not secret:
        raise HTTPException(503, "Payments are not configured yet")
    return key_id, secret


async def _rzp(method: str, path: str, body: dict | None = None) -> dict:
    key_id, secret = _keys()
    async with httpx.AsyncClient(timeout=20, auth=(key_id, secret)) as client:
        resp = await client.request(method, f"{RZP}{path}", json=body)
    if resp.status_code in (401, 403):
        logger.error("Razorpay rejected the API keys (%s)", resp.status_code)
        raise HTTPException(503, "Payments are not available right now")
    if resp.status_code == 429:
        raise HTTPException(429, "Too many requests, try again shortly")
    if resp.status_code >= 400:
        logger.error("Razorpay %s %s failed: %s", method, path, resp.text[:300])
        raise HTTPException(502, "The payment provider could not process this request")
    return resp.json()


async def _plan_id(key: str) -> str:
    key_id, _ = _keys()
    p = plan(key)
    # A new price or name makes a new Razorpay plan; existing subscribers keep the plan they bought.
    name_tag = hashlib.sha256(p["name"].encode()).hexdigest()[:8]
    cfg_id = f"razorpay_plan:{key_id}:{key}:{p['amount']}:{p['currency']}:{name_tag}"
    cfg = await db.config.find_one({"id": cfg_id})
    if cfg:
        return cfg["plan_id"]
    created = await _rzp("POST", "/plans", {
        "period": p["period"], "interval": p["interval"],
        "item": {"name": p["name"], "amount": p["amount"], "currency": p["currency"]},
        "notes": {"app": "fintech-problem-radar", "plan_key": key}})
    await db.config.update_one({"id": cfg_id}, {"$set": {"id": cfg_id, "plan_id": created["id"]}}, upsert=True)
    return created["id"]


def _when(unix) -> datetime | None:
    return datetime.fromtimestamp(unix, timezone.utc) if isinstance(unix, (int, float)) and unix > 0 else None


async def _set_status(subscription_id: str, status: str, extra: dict | None = None) -> None:
    extra = extra or {}
    await db.subscriptions.update_one({"subscription_id": subscription_id},
                                      {"$set": {"status": status, "updated_at": utcnow(), **extra}})
    await db.users.update_one({"subscription.id": subscription_id},
                              {"$set": {"subscription.status": status, "subscription.updated_at": utcnow(),
                                        **{f"subscription.{k}": v for k, v in extra.items()}}})


@router.get("/billing/plans", response_model=PlansOut)
async def plans():
    """The prices the pricing page shows: the same settings the checkout charges."""
    return PlansOut(plans=[PlanOut(plan=k, amount=p["amount"], currency=p["currency"], period=p["period"])
                           for k, p in all_plans().items()])


@router.post("/billing/subscribe", response_model=SubscribeOut)
async def subscribe(body: SubscribeIn, member: dict = Depends(current_member)):
    current = member.get("subscription") or {}
    if current.get("status") in OPEN:
        ends = pro_ends_at(member)
        if ends and current.get("status") == "active":
            raise HTTPException(409, f"Your Pro runs until {ends:%d %b %Y}. You can subscribe again after that")
        if current.get("status") in ("halted", "paused"):
            raise HTTPException(409, "Your last renewal did not go through. Cancel that plan on your account page first")
        raise HTTPException(409, "You already have Pro")
    key_id, _ = _keys()
    p = plan(body.plan)
    sub = await _rzp("POST", "/subscriptions", {
        "plan_id": await _plan_id(body.plan), "total_count": p["total_count"],
        "quantity": 1, "customer_notify": 1, "notes": {"user_id": member["user_id"], "plan": body.plan}})
    await db.subscriptions.insert_one({"subscription_id": sub["id"], "user_id": member["user_id"], "plan": body.plan,
                                       "amount": p["amount"], "currency": p["currency"],
                                       "status": sub.get("status", "created"), "created_at": utcnow()})
    return SubscribeOut(subscription_id=sub["id"], key_id=key_id, plan=body.plan)


@router.post("/billing/verify", response_model=StatusOut)
async def verify(body: VerifyIn, member: dict = Depends(current_member)):
    _, secret = _keys()
    record = await db.subscriptions.find_one({"subscription_id": body.subscription_id, "user_id": member["user_id"]})
    if not record:
        raise HTTPException(404, "Unknown subscription")
    # Razorpay: sign payment id + "|" + the subscription id the server holds, with the key secret.
    expected = hmac.new(secret.encode(), f"{body.razorpay_payment_id}|{record['subscription_id']}".encode(),
                        hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, body.razorpay_signature):
        raise HTTPException(400, "Invalid payment signature")
    if record["status"] in FINAL:  # a late checkout for a plan that has already ended does not switch it back on
        raise HTTPException(409, "This subscription has already ended")
    status = record["status"] if record["status"] == "active" else "authenticated"
    await db.subscriptions.update_one({"subscription_id": record["subscription_id"]},
                                      {"$set": {"status": status, "payment_id": body.razorpay_payment_id, "updated_at": utcnow()}})
    await db.users.update_one({"user_id": member["user_id"]}, {"$set": {"subscription": {
        "id": record["subscription_id"], "plan": record["plan"], "status": status, "updated_at": utcnow()}}})
    return StatusOut(ok=True, status=status)


@router.post("/billing/cancel", response_model=StatusOut)
async def cancel(member: dict = Depends(current_member)):
    sub = member.get("subscription") or {}
    if not sub.get("id") or sub.get("status") not in OPEN:
        raise HTTPException(404, "No active subscription")
    if sub.get("ends_at"):
        raise HTTPException(409, "Pro is already set to end")
    if sub["status"] == "active":
        # Paid for this period: stop renewals and keep Pro until the period ends.
        result = await _rzp("POST", f"/subscriptions/{sub['id']}/cancel", {"cancel_at_cycle_end": 1})
        status = result.get("status", "active")
        ends = _when(result.get("current_end")) if status not in FINAL else None
        if status not in FINAL and not ends:
            logger.warning("Razorpay gave no current_end for %s; Pro ends when its cancelled webhook comes", sub["id"])
    else:
        # No paid period running (not started yet, or a renewal failed): stop now.
        result = await _rzp("POST", f"/subscriptions/{sub['id']}/cancel", {"cancel_at_cycle_end": 0})
        status, ends = result.get("status", "cancelled"), None
    extra = {"cancel_requested_at": utcnow()}
    if ends:
        extra["ends_at"] = ends
    await _set_status(sub["id"], status, extra)
    return StatusOut(ok=True, status=status, ends_at=ends)


@router.post("/razorpay/webhook")
async def razorpay_webhook(request: Request):
    raw = await request.body()
    signature = request.headers.get("x-razorpay-signature", "")
    secret = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "")
    if not secret or not signature:
        raise HTTPException(400, "Missing webhook signature")
    expected = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        raise HTTPException(400, "Invalid webhook signature")
    event_id = request.headers.get("x-razorpay-event-id")
    if event_id and await db.webhook_events.find_one({"event_id": event_id}):
        return {"ok": True, "duplicate": True}
    payload = json.loads(raw)
    event = payload.get("event", "")
    body = payload.get("payload") or {}
    entity = (body.get("subscription") or {}).get("entity") or {}
    if entity.get("id") and event in STATUS_BY_EVENT:
        status = STATUS_BY_EVENT[event]
        record = await db.subscriptions.find_one({"subscription_id": entity["id"]}, {"status": 1})
        if record and record.get("status") in FINAL and status not in FINAL:
            logger.info("Ignored %s for %s: the subscription has already ended", event, entity["id"])
        else:
            extra = {}
            if _when(entity.get("current_end")):
                extra["current_end"] = _when(entity.get("current_end"))
            await _set_status(entity["id"], status, extra)
    elif event.startswith("refund."):
        refund = (body.get("refund") or {}).get("entity") or {}
        logger.info("Razorpay %s: refund %s of %s paise on payment %s (%s); Pro is unchanged",
                    event, refund.get("id"), refund.get("amount"), refund.get("payment_id"), refund.get("status"))
    if event_id:
        try:
            await db.webhook_events.insert_one({"event_id": event_id, "event": event, "received_at": utcnow()})
        except DuplicateKeyError:
            pass
    return {"ok": True}
