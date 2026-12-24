"""F8.3: every send is recorded; temporary failures are retried without sending twice; addresses that bounce
or complain stop getting email; emails carry one-click unsubscribe. Free: send_email is replaced, and the
webhook uses a made-up secret."""
import base64
import hashlib
import hmac
import json
import os
import time
import uuid
from datetime import timedelta
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from fastapi import HTTPException
from pymongo import MongoClient
from starlette.requests import Request

from lib import digest
from lib.email_events import block_reason, signature_ok
from lib.consent import CONSENT_VERSION, entry
from models.schemas import Finding, Prefs, PrefsIn, utcnow
from routers import account
from tests.conftest import API_URL

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")
BASE = "https://radar.example.com"
DAY = "2026-12-25"
TEST_SECRET = "whsec_" + base64.b64encode(b"made-up-test-signing-key").decode()


# ---------- the webhook signature (Svix's own example) ----------

SVIX = dict(secret="whsec_plJ3nmyCDGBKInavdOK15jsl", msg_id="msg_loFOjxBNrRLzqYUf", timestamp="1731705121",
            body=b'{"event_type":"ping","data":{"success":true}}',
            signatures="v1,rAvfW3dJ/X/qxhsaXPOyyCGmRKsaKWcsNccKXlIktD0=")


def _check(**over) -> bool:
    a = {**SVIX, **over}
    return signature_ok(a["secret"], a["msg_id"], a["timestamp"], a["signatures"], a["body"], now=1731705121 + 60)


def test_svix_example_passes():
    assert _check()


@pytest.mark.parametrize("over", [
    {"body": b'{"event_type":"ping","data":{"success":false}}'},
    {"msg_id": "msg_other"},
    {"secret": "whsec_" + base64.b64encode(b"another key").decode()},
    {"secret": "plJ3nmyCDGBKInavdOK15jsl"},           # no whsec_ prefix
    {"signatures": "v2,rAvfW3dJ/X/qxhsaXPOyyCGmRKsaKWcsNccKXlIktD0="},
    {"signatures": ""},
    {"timestamp": "not-a-time"},
])
def test_anything_changed_fails(over):
    assert not _check(**over)


def test_one_good_signature_among_several_is_enough():
    assert _check(signatures="v1,bm90IGl0 v1,rAvfW3dJ/X/qxhsaXPOyyCGmRKsaKWcsNccKXlIktD0=")


def test_an_old_message_fails():
    a = SVIX
    assert not signature_ok(a["secret"], a["msg_id"], a["timestamp"], a["signatures"], a["body"], now=1731705121 + 3600)


@pytest.mark.parametrize("event, reason", [
    ({"type": "email.bounced", "data": {"bounce": {"type": "Permanent", "subType": "Suppressed"}}}, "bounced"),
    ({"type": "email.bounced", "data": {"bounce": {"type": "Temporary"}}}, None),
    ({"type": "email.complained", "data": {}}, "marked as spam"),
    ({"type": "email.delivered", "data": {}}, None),
    ({}, None),
])
def test_which_events_stop_email(event, reason):
    assert block_reason(event) == reason


# ---------- the webhook route ----------

def _signed(event: dict, msg_id: str, secret: str = TEST_SECRET) -> Request:
    body = json.dumps(event).encode()
    ts = str(int(time.time()))
    key = base64.b64decode(secret.split("_", 1)[1])
    sig = base64.b64encode(hmac.new(key, f"{msg_id}.{ts}.".encode() + body, hashlib.sha256).digest()).decode()

    async def receive():
        return {"type": "http.request", "body": body, "more_body": False}
    headers = [(b"svix-id", msg_id.encode()), (b"svix-timestamp", ts.encode()), (b"svix-signature", f"v1,{sig}".encode()),
               (b"content-type", b"application/json")]
    return Request({"type": "http", "method": "POST", "path": "/api/webhooks/resend", "headers": headers,
                    "query_string": b""}, receive)


@pytest.fixture
def subscriber():
    uid = f"bounce-{uuid.uuid4().hex[:8]}"
    user = {"user_id": uid, "email": f"{uid}@example.com", "role": "member", "unsub_token": f"unsub-{uid}",
            "prefs": {**Prefs().model_dump(), "email_on": True}, "email_consent": entry(True, "account page")}
    DB.users.insert_one(dict(user))
    yield user
    DB.users.delete_many({"user_id": uid})
    DB.email_events.delete_many({"id": {"$regex": f"^{uid}"}})


@SESSION_LOOP
async def test_a_permanent_bounce_stops_the_email(subscriber, monkeypatch):
    monkeypatch.setenv("RESEND_WEBHOOK_SECRET", TEST_SECRET)
    event = {"type": "email.bounced", "data": {"to": [subscriber["email"].upper()], "bounce": {"type": "Permanent"}}}
    out = await account.resend_webhook(_signed(event, f"{subscriber['user_id']}-1"))
    assert out["stopped"] == 1
    doc = DB.users.find_one({"user_id": subscriber["user_id"]})
    assert doc["prefs"]["email_on"] is False and doc["email_blocked"]["reason"] == "bounced"
    assert account.to_me(doc).email_blocked == "bounced"
    again = await account.resend_webhook(_signed(event, f"{subscriber['user_id']}-1"))
    assert again["duplicate"]  # Resend retries; each event counts once


@SESSION_LOOP
async def test_a_temporary_bounce_changes_nothing(subscriber, monkeypatch):
    monkeypatch.setenv("RESEND_WEBHOOK_SECRET", TEST_SECRET)
    event = {"type": "email.bounced", "data": {"to": [subscriber["email"]], "bounce": {"type": "Temporary"}}}
    out = await account.resend_webhook(_signed(event, f"{subscriber['user_id']}-2"))
    assert out["ignored"] == "email.bounced"
    assert DB.users.find_one({"user_id": subscriber["user_id"]})["prefs"]["email_on"] is True


@SESSION_LOOP
async def test_the_webhook_refuses_a_bad_signature_and_waits_for_its_secret(subscriber, monkeypatch):
    event = {"type": "email.complained", "data": {"to": [subscriber["email"]]}}
    monkeypatch.delenv("RESEND_WEBHOOK_SECRET", raising=False)
    with pytest.raises(HTTPException) as err:
        await account.resend_webhook(_signed(event, f"{subscriber['user_id']}-3"))
    assert err.value.status_code == 503
    monkeypatch.setenv("RESEND_WEBHOOK_SECRET", TEST_SECRET)
    forged = "whsec_" + base64.b64encode(b"someone else").decode()
    with pytest.raises(HTTPException) as err:
        await account.resend_webhook(_signed(event, f"{subscriber['user_id']}-4", secret=forged))
    assert err.value.status_code == 401
    assert DB.users.find_one({"user_id": subscriber["user_id"]})["prefs"]["email_on"] is True


@SESSION_LOOP
async def test_turning_email_back_on_clears_the_stop(subscriber):
    DB.users.update_one({"user_id": subscriber["user_id"]},
                        {"$set": {"prefs.email_on": False, "email_blocked": {"reason": "bounced", "at": utcnow()}}})
    member = DB.users.find_one({"user_id": subscriber["user_id"]}, {"_id": 0})
    me = await account.update_prefs(PrefsIn(email_on=True, consent_version=CONSENT_VERSION), member)
    assert me.email_blocked is None and me.prefs.email_on
    assert "email_blocked" not in DB.users.find_one({"user_id": subscriber["user_id"]})


# ---------- one-click unsubscribe (F8.3c) ----------

def test_one_click_unsubscribe_needs_no_sign_in(subscriber):
    with httpx.Client(base_url=API_URL, timeout=30) as anon:  # what a mail app sends: a form body, no cookie
        r = anon.post("/unsubscribe/one-click", params={"token": subscriber["unsub_token"]},
                      content="List-Unsubscribe=One-Click", headers={"content-type": "application/x-www-form-urlencoded"})
        assert r.status_code == 200, r.text
        assert anon.post("/unsubscribe/one-click", params={"token": "not-a-real-token"}).status_code == 404
    assert DB.users.find_one({"user_id": subscriber["user_id"]})["prefs"]["email_on"] is False


def test_the_headers_point_at_the_one_click_link():
    h = digest.unsubscribe_headers({"unsub_token": "abc def"}, BASE)
    assert h == {"List-Unsubscribe": f"<{BASE}/api/unsubscribe/one-click?token=abc%20def>",
                 "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}
    assert digest.unsubscribe_headers({}, BASE) == {}


# ---------- records and retries (F8.3a, F8.3b) ----------

@pytest.fixture
def run(monkeypatch):
    """One subscriber in an environment of its own, a fresh sweep, and a send_email that does what we say."""
    env = f"retry-{uuid.uuid4().hex[:8]}"
    monkeypatch.setattr(digest, "IN_ENV", {"env": env})
    user = {"user_id": f"{env}-u", "email": f"{env}@example.com", "env": env, "role": "member", "unsub_token": f"{env}-tok",
            "prefs": {"email_on": True, "categories": ["regulation"], "markets": ["UK"]}, "email_consent": entry(True, "account page")}
    DB.users.insert_one(dict(user))
    docs = [Finding(title=f"{env} rule {i}", category="regulation", severity=3, market="UK", summary="s", product_idea="p",
                    source_url=f"https://uk.example.com/{env}/{i}", status="published",
                    published_at=utcnow() - timedelta(hours=2)).model_dump() for i in range(3)]
    DB.findings.insert_many(docs)

    async def state():
        return False, utcnow() - timedelta(hours=3)
    monkeypatch.setattr(digest, "sweep_state", state)
    sent, answers = [], []

    async def fake_send(**kw):
        sent.append(kw)
        answer = answers.pop(0) if answers else "ok"
        if isinstance(answer, int):
            raise HTTPException(answer, "made-up failure")
        return f"email-{len(sent)}"
    monkeypatch.setattr(digest, "send_email", fake_send)
    yield {"env": env, "user": user, "sent": sent, "answers": answers}
    DB.users.delete_many({"env": env})
    DB.findings.delete_many({"title": {"$regex": f"^{env} "}})
    DB.digest_sends.delete_many({"user_id": user["user_id"]})
    DB.sent_findings.delete_many({"user_id": user["user_id"]})
    DB.digest_runs.delete_many({"day": DAY})


def _row(run) -> dict:
    return DB.digest_sends.find_one({"user_id": run["user"]["user_id"], "day": DAY})


@SESSION_LOOP
async def test_a_temporary_failure_is_retried_with_the_same_email(run):
    run["answers"].append(502)
    first = await digest.send_daily_emails(BASE, DAY)
    assert first["failed"] == 1 and "stopped" not in first  # a 502 doesn't stop the run for others
    assert (_row(run)["status"], _row(run)["code"], _row(run)["temporary"]) == ("failed", 502, True)
    # a more severe finding arrives before the catch-up run; the retry still sends the planned email
    DB.findings.insert_one(Finding(title=f"{run['env']} urgent", category="regulation", severity=5, market="UK",
                                   summary="s", product_idea="p", source_url=f"https://uk.example.com/{run['env']}/u",
                                   status="published", published_at=utcnow()).model_dump())
    second = await digest.send_daily_emails(BASE, DAY)
    assert second["sent"] == 1 and _row(run)["status"] == "sent" and _row(run)["attempts"] == 2
    assert run["sent"][0]["html"] == run["sent"][1]["html"] and "urgent" not in run["sent"][1]["html"]
    assert run["sent"][0]["idempotency_key"] == run["sent"][1]["idempotency_key"]
    assert (await digest.send_daily_emails(BASE, DAY))["already"] == 1 and len(run["sent"]) == 2


@SESSION_LOOP
async def test_a_permanent_failure_is_not_retried(run):
    run["answers"].append(422)
    await digest.send_daily_emails(BASE, DAY)
    assert (await digest.send_daily_emails(BASE, DAY))["already"] == 1
    assert len(run["sent"]) == 1 and _row(run)["temporary"] is False


@SESSION_LOOP
async def test_retries_stop_after_three_tries(run):
    run["answers"].extend([502, 502, 502])
    for _ in range(4):
        await digest.send_daily_emails(BASE, DAY)
    assert len(run["sent"]) == 3 and (_row(run)["status"], _row(run)["attempts"]) == ("failed", 3)


@SESSION_LOOP
async def test_a_send_cut_off_midway_is_tried_again_later(run):
    DB.digest_sends.insert_one({"user_id": run["user"]["user_id"], "day": DAY, "status": "sending", "attempts": 1,
                                "created_at": utcnow() - timedelta(hours=1), "updated_at": utcnow() - timedelta(hours=1)})
    out = await digest.send_daily_emails(BASE, DAY)
    assert out["sent"] == 1 and _row(run)["attempts"] == 2


@SESSION_LOOP
async def test_each_email_carries_one_click_unsubscribe(run):
    await digest.send_daily_emails(BASE, DAY)
    assert run["sent"][0]["email_headers"]["List-Unsubscribe"].endswith(f"token={run['env']}-tok>")
