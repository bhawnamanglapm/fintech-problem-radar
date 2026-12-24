"""Billing (F16.1d): paying, a failed payment, renewal, a failed renewal, cancelling and refunds, against a fake Razorpay.
Nothing reaches Razorpay and no money moves: `_rzp` is replaced, and webhooks are signed here with a test secret."""

import hashlib
import hmac
import json
import time
import uuid
from datetime import datetime, timedelta

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI

import routers.billing as billing
from lib.db import db
from lib.members import current_member, is_pro

SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")
pytestmark = SESSION_LOOP
WEBHOOK_SECRET = "whsec-test-only"
KEY_SECRET = "key-secret-test-only"


class FakeRazorpay:
    """Answers the calls billing.py makes, and records them."""

    def __init__(self):
        self.calls: list[tuple[str, str, dict | None]] = []
        self.cancel_answer: dict = {}

    async def __call__(self, method, path, body=None):
        self.calls.append((method, path, body))
        if path == "/plans":
            return {"id": f"plan_{uuid.uuid4().hex[:10]}"}
        if path == "/subscriptions":
            return {"id": f"sub_{uuid.uuid4().hex[:12]}", "status": "created"}
        if path.endswith("/cancel"):
            return self.cancel_answer or {"status": "cancelled"}
        raise AssertionError(f"unexpected Razorpay call {method} {path}")

    def posts(self, path):
        return [c for c in self.calls if c[1] == path]


@pytest.fixture
def rzp(monkeypatch):
    fake = FakeRazorpay()
    monkeypatch.setattr(billing, "_rzp", fake)
    monkeypatch.setenv("RAZORPAY_KEY_ID", f"rzp_test_fake{uuid.uuid4().hex[:8]}")
    monkeypatch.setenv("RAZORPAY_KEY_SECRET", KEY_SECRET)
    monkeypatch.setenv("RAZORPAY_WEBHOOK_SECRET", WEBHOOK_SECRET)
    for name in ("PRO_MONTHLY_PAISE", "PRO_YEARLY_PAISE", "PRO_MONTHLY_NAME", "PRO_YEARLY_NAME"):
        monkeypatch.delenv(name, raising=False)
    return fake


@pytest_asyncio.fixture(loop_scope="session")
async def person():
    uid = f"billtest{uuid.uuid4().hex[:10]}"
    await db.users.insert_one({"user_id": uid, "email": f"{uid}@example.com", "role": "member"})
    app = FastAPI()
    app.include_router(billing.router)

    async def me():
        return {**(await db.users.find_one({"user_id": uid}, {"_id": 0})), "role": "member"}

    app.dependency_overrides[current_member] = me
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        client.uid = uid
        yield client
    await db.users.delete_many({"user_id": uid})
    await db.subscriptions.delete_many({"user_id": uid})
    await db.webhook_events.delete_many({"event_id": {"$regex": f"^{uid}"}})
    await db.config.delete_many({"id": {"$regex": "^razorpay_plan:rzp_test_fake"}})


async def _member(client) -> dict:
    return await db.users.find_one({"user_id": client.uid}, {"_id": 0})


async def _subscribe_and_pay(client, plan="monthly") -> str:
    sub = (await client.post("/billing/subscribe", json={"plan": plan})).json()
    payment = f"pay_{uuid.uuid4().hex[:10]}"
    signature = hmac.new(KEY_SECRET.encode(), f"{payment}|{sub['subscription_id']}".encode(), hashlib.sha256).hexdigest()
    res = await client.post("/billing/verify", json={"subscription_id": sub["subscription_id"],
                                                    "razorpay_payment_id": payment, "razorpay_signature": signature})
    assert res.status_code == 200, res.text
    return sub["subscription_id"]


async def _webhook(client, event, entity=None, *, event_id=None, secret=WEBHOOK_SECRET, extra=None):
    payload = {"entity": "event", "event": event, "payload": {}, "created_at": int(time.time())}
    if entity is not None:
        payload["payload"]["subscription"] = {"entity": entity}
    payload["payload"].update(extra or {})
    raw = json.dumps(payload).encode()
    headers = {"x-razorpay-signature": hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest(),
               "x-razorpay-event-id": event_id or f"{client.uid}-{uuid.uuid4().hex[:8]}",
               "content-type": "application/json"}
    return await client.post("/razorpay/webhook", content=raw, headers=headers)


async def test_plans_default_to_one_rupee_and_follow_the_settings(rzp, person, monkeypatch):
    plans = {p["plan"]: p for p in (await person.get("/billing/plans")).json()["plans"]}
    assert plans["monthly"]["amount"] == 100 and plans["yearly"]["amount"] == 100
    assert plans["monthly"]["currency"] == "INR" and plans["yearly"]["period"] == "yearly"
    monkeypatch.setenv("PRO_MONTHLY_PAISE", "19900")
    monkeypatch.setenv("PRO_YEARLY_PAISE", "50")      # below ₹1: ignored
    plans = {p["plan"]: p for p in (await person.get("/billing/plans")).json()["plans"]}
    assert plans["monthly"]["amount"] == 19900 and plans["yearly"]["amount"] == 100
    monkeypatch.setenv("PRO_YEARLY_PAISE", "ten")     # not a number: ignored
    assert (await person.get("/billing/plans")).json()["plans"][1]["amount"] == 100


async def test_checkout_charges_the_configured_price_and_reuses_the_plan(rzp, person, monkeypatch):
    monkeypatch.setenv("PRO_MONTHLY_PAISE", "19900")
    monkeypatch.setenv("PRO_MONTHLY_NAME", "Radar Pro monthly")
    assert (await person.post("/billing/subscribe", json={"plan": "monthly"})).status_code == 200
    assert (await person.post("/billing/subscribe", json={"plan": "monthly"})).status_code == 200  # checkout reopened
    made = rzp.posts("/plans")
    assert len(made) == 1
    assert made[0][2]["item"] == {"name": "Radar Pro monthly", "amount": 19900, "currency": "INR"}
    monkeypatch.setenv("PRO_MONTHLY_PAISE", "24900")  # a new price is a new Razorpay plan
    await person.post("/billing/subscribe", json={"plan": "monthly"})
    assert [c[2]["item"]["amount"] for c in rzp.posts("/plans")] == [19900, 24900]


async def test_payments_need_keys(person, monkeypatch):
    monkeypatch.delenv("RAZORPAY_KEY_ID", raising=False)
    monkeypatch.delenv("RAZORPAY_KEY_SECRET", raising=False)
    assert (await person.post("/billing/subscribe", json={"plan": "yearly"})).status_code == 503


async def test_payment_success_gives_pro(rzp, person):
    await _subscribe_and_pay(person, "yearly")
    member = await _member(person)
    assert member["subscription"]["status"] == "authenticated" and member["subscription"]["plan"] == "yearly"
    assert is_pro(member)
    assert (await person.post("/billing/subscribe", json={"plan": "monthly"})).status_code == 409


async def test_failed_or_abandoned_payment_gives_nothing(rzp, person):
    sub = (await person.post("/billing/subscribe", json={"plan": "monthly"})).json()
    res = await person.post("/billing/verify", json={"subscription_id": sub["subscription_id"],
                                                    "razorpay_payment_id": "pay_x", "razorpay_signature": "0" * 64})
    assert res.status_code == 400
    member = await _member(person)
    assert not member.get("subscription") and not is_pro(member)
    other = await person.post("/billing/verify", json={"subscription_id": "sub_not_mine",
                                                      "razorpay_payment_id": "pay_x", "razorpay_signature": "0" * 64})
    assert other.status_code == 404


async def test_renewal_keeps_pro_and_a_failed_renewal_ends_it_after_the_retries(rzp, person):
    sub_id = await _subscribe_and_pay(person)
    end = int(time.time()) + 30 * 86400
    assert (await _webhook(person, "subscription.activated", {"id": sub_id})).status_code == 200
    assert (await _webhook(person, "subscription.charged", {"id": sub_id, "current_end": end})).status_code == 200
    member = await _member(person)
    assert member["subscription"]["status"] == "active" and is_pro(member)
    assert int(member["subscription"]["current_end"].timestamp()) == end
    await _webhook(person, "subscription.pending", {"id": sub_id})   # renewal failed, Razorpay retries
    assert is_pro(await _member(person))
    await _webhook(person, "subscription.halted", {"id": sub_id})    # retries used up
    member = await _member(person)
    assert member["subscription"]["status"] == "halted" and not is_pro(member)
    res = await person.post("/billing/subscribe", json={"plan": "monthly"})
    assert res.status_code == 409 and "Cancel" in res.json()["detail"]


async def test_cancelling_keeps_pro_until_the_paid_period_ends(rzp, person):
    sub_id = await _subscribe_and_pay(person)
    await _webhook(person, "subscription.charged", {"id": sub_id})
    period_end = int(time.time()) + 20 * 86400
    rzp.cancel_answer = {"id": sub_id, "status": "active", "current_end": period_end}
    res = await person.post("/billing/cancel")
    assert res.status_code == 200
    assert rzp.posts(f"/subscriptions/{sub_id}/cancel")[0][2] == {"cancel_at_cycle_end": 1}
    assert int(datetime.fromisoformat(res.json()["ends_at"]).timestamp()) == period_end
    member = await _member(person)
    assert member["subscription"]["status"] == "active" and is_pro(member)
    assert (await person.post("/billing/cancel")).status_code == 409
    again = await person.post("/billing/subscribe", json={"plan": "monthly"})
    assert again.status_code == 409 and "runs until" in again.json()["detail"]
    await _webhook(person, "subscription.cancelled", {"id": sub_id})  # the period ended
    assert not is_pro(await _member(person))
    await _webhook(person, "subscription.charged", {"id": sub_id})    # a late, out-of-order event
    member = await _member(person)
    assert member["subscription"]["status"] == "cancelled" and not is_pro(member)


async def test_pro_ends_on_time_even_if_the_cancelled_webhook_never_comes(rzp, person):
    sub_id = await _subscribe_and_pay(person)
    await _webhook(person, "subscription.charged", {"id": sub_id})
    rzp.cancel_answer = {"id": sub_id, "status": "active", "current_end": int(time.time()) + 3600}
    await person.post("/billing/cancel")
    assert is_pro(await _member(person))
    await db.users.update_one({"user_id": person.uid},
                              {"$set": {"subscription.ends_at": billing.utcnow() - timedelta(seconds=1)}})
    assert not is_pro(await _member(person))


async def test_cancelling_before_the_first_cycle_stops_now(rzp, person):
    sub_id = await _subscribe_and_pay(person)  # authenticated: no billing cycle running yet
    rzp.cancel_answer = {"id": sub_id, "status": "cancelled"}
    res = await person.post("/billing/cancel")
    assert res.status_code == 200 and res.json()["status"] == "cancelled" and res.json()["ends_at"] is None
    assert rzp.posts(f"/subscriptions/{sub_id}/cancel")[0][2] == {"cancel_at_cycle_end": 0}
    assert not is_pro(await _member(person))
    assert (await person.post("/billing/cancel")).status_code == 404


async def test_a_refund_is_logged_and_does_not_change_pro(rzp, person, caplog):
    sub_id = await _subscribe_and_pay(person)
    await _webhook(person, "subscription.charged", {"id": sub_id})
    refund = {"refund": {"entity": {"id": "rfnd_test", "amount": 100, "payment_id": "pay_x", "status": "processed"}}}
    with caplog.at_level("INFO", logger="routers.billing"):
        assert (await _webhook(person, "refund.processed", extra=refund)).status_code == 200
    assert "rfnd_test" in caplog.text
    member = await _member(person)
    assert member["subscription"]["status"] == "active" and is_pro(member)


async def test_webhooks_are_signed_and_counted_once(rzp, person):
    sub_id = await _subscribe_and_pay(person)
    assert (await _webhook(person, "subscription.halted", {"id": sub_id}, secret="wrong")).status_code == 400
    assert is_pro(await _member(person))
    event_id = f"{person.uid}-dup"
    assert (await _webhook(person, "subscription.halted", {"id": sub_id}, event_id=event_id)).status_code == 200
    await db.users.update_one({"user_id": person.uid}, {"$set": {"subscription.status": "active"}})
    again = await _webhook(person, "subscription.halted", {"id": sub_id}, event_id=event_id)
    assert again.json().get("duplicate") is True
    assert (await _member(person))["subscription"]["status"] == "active"
