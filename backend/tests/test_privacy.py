"""F9: email consent (unticked by default, recorded), unsubscribe records the withdrawal, and account deletion
removes the person's data. Free: no email is sent and no payment is made."""
import os
import uuid
from datetime import timedelta
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

from lib import digest
from lib.consent import CONSENT_TEXT, CONSENT_VERSION, entry
from models.schemas import Finding, Prefs, utcnow
from routers.findings import public_config
from tests.conftest import API_URL
from tests.test_auth import _sign_in_by_link

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")
PREFS = {"categories": ["regulation"], "markets": ["UK"]}


@pytest.fixture
def member():
    """A signed-in account, made the way a real sign-up makes it; removed afterwards whatever happens."""
    email = f"privacy-{uuid.uuid4().hex[:10]}@example.com"
    client = httpx.Client(base_url=API_URL, timeout=30)
    _sign_in_by_link(client, email)
    user = DB.users.find_one({"email": email}, {"_id": 0})
    yield client, user
    client.close()
    DB.users.delete_many({"email": email})
    DB.sessions.delete_many({"user_id": user["user_id"]})
    DB.login_tokens.delete_many({"email": email})
    DB.saved_views.delete_many({"user_id": user["user_id"]})


def _consent(user_id: str) -> tuple[dict | None, list]:
    doc = DB.users.find_one({"user_id": user_id}, {"email_consent": 1, "consent_log": 1})
    return doc.get("email_consent"), doc.get("consent_log", [])


# ---------- F9.1 consent ----------

def test_a_new_account_has_email_off_and_is_asked(member):
    client, user = member
    assert Prefs().email_on is False and user["prefs"]["email_on"] is False
    me = client.get("/me").json()
    assert me["prefs"]["email_on"] is False and me["email_consent"] is None
    assert me["consent_text"] == CONSENT_TEXT and me["consent_version"] == CONSENT_VERSION


def test_email_turns_on_only_with_the_box_and_the_wording_version(member):
    client, user = member
    assert client.put("/me/prefs", json={**PREFS, "email_on": True}).status_code == 422
    assert client.put("/me/prefs", json={**PREFS, "email_on": True, "consent_version": "2020-01-01"}).status_code == 409
    assert _consent(user["user_id"]) == (None, [])
    r = client.put("/me/prefs", json={**PREFS, "email_on": True, "consent_version": CONSENT_VERSION,
                                      "consent_source": "first screen"})
    assert r.status_code == 200, r.text
    assert r.json()["prefs"]["email_on"] is True
    latest, log = _consent(user["user_id"])
    assert (latest["given"], latest["source"], latest["version"]) == (True, "first screen", CONSENT_VERSION)
    assert latest["at"] > utcnow().replace(tzinfo=None) - timedelta(minutes=5) and log == [latest]
    # saving other choices while email stays on adds nothing to the history
    assert client.put("/me/prefs", json={**PREFS, "markets": ["EU"], "email_on": True}).status_code == 200
    assert len(_consent(user["user_id"])[1]) == 1
    # unticking on the account page withdraws, and is recorded
    off = client.put("/me/prefs", json={**PREFS, "email_on": False})
    assert off.json()["prefs"]["email_on"] is False and off.json()["email_consent"]["given"] is False
    latest, log = _consent(user["user_id"])
    assert (latest["given"], latest["source"]) == (False, "account page") and len(log) == 2


def test_no_thanks_on_the_first_screen_is_saved(member):
    client, user = member
    r = client.put("/me/prefs", json={**PREFS, "email_on": False, "consent_source": "first screen"})
    assert r.json()["email_consent"]["given"] is False and r.json()["email_consent"]["source"] == "first screen"
    assert DB.users.find_one({"user_id": user["user_id"]})["prefs"]["email_on"] is False


@SESSION_LOOP
async def test_an_account_from_before_consent_is_not_emailed(monkeypatch):
    """Accounts made before F9.1 had email on by default. Without a consent record they are not emailed and
    their box shows unticked."""
    from routers.account import to_me
    env = f"consent-{uuid.uuid4().hex[:8]}"
    monkeypatch.setattr(digest, "IN_ENV", {"env": env})
    old = {"user_id": f"{env}-old", "email": f"{env}-old@example.com", "env": env, "role": "member",
           "unsub_token": f"{env}-o", "prefs": {"email_on": True, **PREFS}}
    new = {**old, "user_id": f"{env}-new", "email": f"{env}-new@example.com", "unsub_token": f"{env}-n",
           "email_consent": entry(True, "account page")}
    assert to_me(old).prefs.email_on is False and to_me(new).prefs.email_on is True
    DB.users.insert_many([dict(old), dict(new)])
    DB.findings.insert_one(Finding(title=f"{env} rule", category="regulation", severity=3, market="UK", summary="s",
                                   product_idea="p", source_url=f"https://uk.example.com/{env}", status="published",
                                   published_at=utcnow() - timedelta(hours=2)).model_dump())
    sent = []

    async def fake_send(**kw):
        sent.append(kw["to"][0])
        return "email-1"

    async def state():
        return False, utcnow() - timedelta(hours=3)
    monkeypatch.setattr(digest, "send_email", fake_send)
    monkeypatch.setattr(digest, "sweep_state", state)
    try:
        await digest.send_daily_emails("https://radar.example.com", "2026-12-26")
        assert sent == [new["email"]]
    finally:
        DB.users.delete_many({"env": env})
        DB.findings.delete_many({"title": f"{env} rule"})
        DB.digest_sends.delete_many({"user_id": {"$in": [old["user_id"], new["user_id"]]}})
        DB.sent_findings.delete_many({"user_id": {"$in": [old["user_id"], new["user_id"]]}})
        DB.digest_runs.delete_many({"day": "2026-12-26"})


# ---------- F9.2 unsubscribe ----------

@pytest.mark.parametrize("how, source", [("link", "unsubscribe link"), ("one-click", "one-click unsubscribe")])
def test_unsubscribing_without_sign_in_records_the_withdrawal(member, how, source):
    client, user = member
    client.put("/me/prefs", json={**PREFS, "email_on": True, "consent_version": CONSENT_VERSION})
    token = user["unsub_token"]
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        def click():
            if how == "link":
                return anon.post("/unsubscribe", json={"token": token})
            return anon.post("/unsubscribe/one-click", params={"token": token}, content="List-Unsubscribe=One-Click",
                             headers={"content-type": "application/x-www-form-urlencoded"})
        assert click().status_code == 200
        assert click().status_code == 200  # a second click is fine and changes nothing
        assert anon.post("/unsubscribe", json={"token": "not-a-real-token"}).status_code == 404
    latest, log = _consent(user["user_id"])
    assert (latest["given"], latest["source"]) == (False, source) and len(log) == 2
    assert client.get("/me").json()["prefs"]["email_on"] is False


def test_the_email_offers_a_preferences_link_and_says_it_is_not_advice():
    f = Finding(id="f1", title="A rule", category="regulation", severity=3, market="UK", summary="s",
                product_idea="p", source_url="https://uk.example.com/r", status="published", published_at=utcnow())
    _subject, html, text = digest.render_digest({"unsub_token": "tok"}, [f.model_dump()] * 3, "https://radar.example.com")
    for body in (html, text):
        assert "Change what you get" in body and "https://radar.example.com/account" in body
        assert "not legal or investment advice" in body


# ---------- F9.3 deletion ----------

def test_deleting_an_account_removes_the_person(member):
    client, user = member
    uid, email = user["user_id"], user["email"]
    other = httpx.Client(base_url=API_URL, timeout=30)  # the same person signed in on another device
    _sign_in_by_link(other, email)
    try:
        assert client.post("/views", json={"name": "UK rules", "filters": {"market": "UK"}}).status_code == 200
        assert client.put("/auth/password", json={"password": "a long test passphrase"}).status_code == 200
        report_id, review_id = uuid.uuid4().hex, uuid.uuid4().hex
        DB.sent_findings.insert_one({"user_id": uid, "finding_id": "f1", "day": "2026-12-26"})
        DB.digest_sends.insert_one({"user_id": uid, "day": "2026-12-26", "status": "sent"})
        DB.auth_hits.insert_many([{"id": f"link-email:{email}:1", "count": 1, "expires_at": utcnow()},
                                  {"id": f"pw-set:{uid}:1", "count": 1, "expires_at": utcnow()}])
        DB.error_reports.insert_one({"id": report_id, "finding_id": "f1", "message": "wrong date", "email": email,
                                     "user_id": uid, "status": "open"})
        DB.finding_reviews.insert_one({"id": review_id, "finding_id": "f1", "action": "approve", "by": email})

        assert client.post("/me/delete", json={"confirm_email": "someone-else@example.com"}).status_code == 422
        r = client.post("/me/delete", json={"confirm_email": email.upper()})
        assert r.status_code == 200, r.text
        assert "radar_session" not in client.cookies

        assert client.get("/me").status_code == 401 and other.get("/me").status_code == 401
        assert DB.users.count_documents({"user_id": uid}) == 0
        for coll in ("sessions", "saved_views", "sent_findings", "digest_sends"):
            assert DB[coll].count_documents({"user_id": uid}) == 0, coll
        assert DB.login_tokens.count_documents({"email": email}) == 0
        assert DB.auth_hits.count_documents({"id": {"$in": [f"link-email:{email}:1", f"pw-set:{uid}:1"]}}) == 0
        report = DB.error_reports.find_one({"id": report_id})
        assert report["email"] is None and report["user_id"] is None and report["message"] == "wrong date"
        assert DB.finding_reviews.find_one({"id": review_id})["by"] == "deleted account"
    finally:
        other.close()
        DB.error_reports.delete_many({"finding_id": "f1", "message": "wrong date"})
        DB.finding_reviews.delete_many({"finding_id": "f1", "action": "approve", "by": {"$in": [email, "deleted account"]}})
        DB.sent_findings.delete_many({"user_id": uid})
        DB.digest_sends.delete_many({"user_id": uid})
        DB.auth_hits.delete_many({"id": {"$in": [f"link-email:{email}:1", f"pw-set:{uid}:1"]}})
        DB.sessions.delete_many({"user_id": uid})


def test_deleting_waits_until_a_paid_plan_cannot_renew(member):
    client, user = member
    DB.users.update_one({"user_id": user["user_id"]},
                        {"$set": {"subscription": {"id": "sub_test", "plan": "monthly", "status": "active"}}})
    r = client.post("/me/delete", json={"confirm_email": user["email"]})
    assert r.status_code == 409 and "Cancel" in r.json()["detail"]
    assert DB.users.count_documents({"user_id": user["user_id"]}) == 1
    DB.users.update_one({"user_id": user["user_id"]}, {"$set": {"subscription.status": "cancelled"}})
    assert client.post("/me/delete", json={"confirm_email": user["email"]}).status_code == 200


def test_deleting_from_another_site_is_refused(member):
    client, user = member
    r = client.post("/me/delete", json={"confirm_email": user["email"]}, headers={"origin": "https://evil.example"})
    assert r.status_code == 403
    assert DB.users.count_documents({"user_id": user["user_id"]}) == 1


# ---------- F9.4 ----------

@SESSION_LOOP
async def test_the_contact_address_comes_from_settings(monkeypatch):
    monkeypatch.delenv("CONTACT_EMAIL", raising=False)
    assert (await public_config()).contact_email is None
    monkeypatch.setenv("CONTACT_EMAIL", " hello@example.com ")
    assert (await public_config()).contact_email == "hello@example.com"
