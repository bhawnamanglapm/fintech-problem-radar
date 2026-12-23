"""Pro subscriptions on the owner's Razorpay account (REST API over httpx)."""

import hashlib
import hmac
import json
import logging
import os

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from pymongo.errors import DuplicateKeyError

from lib.db import db
from lib.members import current_member
from models.schemas import StatusOut, SubscribeIn, SubscribeOut, VerifyIn, utcnow

logger = logging.getLogger(__name__)
router = APIRouter()
RZP = "https://api.razorpay.com/v1"
# Server-side catalog: the browser only ever sends "monthly" or "yearly".
PLANS = {
    "monthly": {"period": "monthly", "interval": 1, "amount": 100, "name": "Fintech Problem Radar Pro — monthly", "total_count": 120},
    "yearly": {"period": "yearly", "interval": 1, "amount": 100, "name": "Fintech Problem Radar Pro — yearly", "total_count": 10},
}
STATUS_BY_EVENT = {
    "subscription.authenticated": "authenticated", "subscription.activated": "active",
    "subscription.charged": "active", "subscription.resumed": "active",
    "subscription.pending": "pending", "subscription.halted": "halted", "subscription.paused": "paused",
    "subscription.cancelled": "cancelled", "subscription.completed": "completed",
}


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


async def _plan_id(plan: str) -> str:
    key_id, _ = _keys()
    cfg_id = f"razorpay_plan:{key_id}:{plan}:{PLANS[plan]['amount']}"
    cfg = await db.config.find_one({"id": cfg_id})
    if cfg:
        return cfg["plan_id"]
    p = PLANS[plan]
    created = await _rzp("POST", "/plans", {
        "period": p["period"], "interval": p["interval"],
        "item": {"name": p["name"], "amount": p["amount"], "currency": "INR"},
        "notes": {"app": "fintech-problem-radar", "plan_key": plan}})
    await db.config.update_one({"id": cfg_id}, {"$set": {"id": cfg_id, "plan_id": created["id"]}}, upsert=True)
    return created["id"]


async def _set_status(subscription_id: str, status: str) -> None:
    await db.subscriptions.update_one({"subscription_id": subscription_id},
                                      {"$set": {"status": status, "updated_at": utcnow()}})
    await db.users.update_one({"subscription.id": subscription_id},
                              {"$set": {"subscription.status": status, "subscription.updated_at": utcnow()}})


@router.post("/billing/subscribe", response_model=SubscribeOut)
async def subscribe(body: SubscribeIn, member: dict = Depends(current_member)):
    if (member.get("subscription") or {}).get("status") in ("authenticated", "active"):
        raise HTTPException(409, "You already have Pro")
    key_id, _ = _keys()
    sub = await _rzp("POST", "/subscriptions", {
        "plan_id": await _plan_id(body.plan), "total_count": PLANS[body.plan]["total_count"],
        "quantity": 1, "customer_notify": 1, "notes": {"user_id": member["user_id"], "plan": body.plan}})
    await db.subscriptions.insert_one({"subscription_id": sub["id"], "user_id": member["user_id"], "plan": body.plan,
                                       "status": sub.get("status", "created"), "created_at": utcnow()})
    return SubscribeOut(subscription_id=sub["id"], key_id=key_id, plan=body.plan)


@router.post("/billing/verify", response_model=StatusOut)
async def verify(body: VerifyIn, member: dict = Depends(current_member)):
    _, secret = _keys()
    record = await db.subscriptions.find_one({"subscription_id": body.subscription_id, "user_id": member["user_id"]})
    if not record:
        raise HTTPException(404, "Unknown subscription")
    expected = hmac.new(secret.encode(), f"{body.razorpay_payment_id}|{record['subscription_id']}".encode(),
                        hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, body.razorpay_signature):
        raise HTTPException(400, "Invalid payment signature")
    status = record["status"] if record["status"] == "active" else "authenticated"
    await db.subscriptions.update_one({"subscription_id": record["subscription_id"]},
                                      {"$set": {"status": status, "payment_id": body.razorpay_payment_id, "updated_at": utcnow()}})
    await db.users.update_one({"user_id": member["user_id"]}, {"$set": {"subscription": {
        "id": record["subscription_id"], "plan": record["plan"], "status": status, "updated_at": utcnow()}}})
    return StatusOut(ok=True, status=status)


@router.post("/billing/cancel", response_model=StatusOut)
async def cancel(member: dict = Depends(current_member)):
    sub = member.get("subscription") or {}
    if not sub.get("id") or sub.get("status") in ("cancelled", "completed"):
        raise HTTPException(404, "No active subscription")
    result = await _rzp("POST", f"/subscriptions/{sub['id']}/cancel", {"cancel_at_cycle_end": 0})
    status = result.get("status", "cancelled")
    await _set_status(sub["id"], status)
    return StatusOut(ok=True, status=status)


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
    if event_id:
        try:
            await db.webhook_events.insert_one({"event_id": event_id, "received_at": utcnow()})
        except DuplicateKeyError:
            return {"ok": True, "duplicate": True}
    payload = json.loads(raw)
    event = payload.get("event", "")
    entity = (payload.get("payload", {}).get("subscription") or {}).get("entity") or {}
    if entity.get("id") and event in STATUS_BY_EVENT:
        await _set_status(entity["id"], STATUS_BY_EVENT[event])
    return {"ok": True}
