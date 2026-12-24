"""Phone notifications (lib/push.py) and choices made in the Claude app. Free: nothing leaves this computer."""
import base64
import json
import uuid
from types import SimpleNamespace

import http_ece
import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from lib import approval, push
from lib.db import db
from routers.review import apply_decisions
from tests.conftest import API_URL
from tests.test_approval import setup  # noqa: F401 - the admin, the pending finding and a client
from tests.test_feedback import DB

SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")
BASE = "https://radar.example.com"


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


@pytest.fixture
def phone(setup, monkeypatch):  # noqa: F811
    """A subscribed phone that can decrypt what it is sent."""
    _c, user, f = setup
    monkeypatch.setenv("WEBHOOK_CRON_SECRET", "test-secret")
    key, secret = ec.generate_private_key(ec.SECP256R1()), b"0123456789abcdef"
    point = key.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
    sub = {"user_id": user["user_id"], "endpoint": f"https://fcm.googleapis.com/fcm/send/{uuid.uuid4().hex}",
           "keys": {"p256dh": _b64(point), "auth": _b64(secret)}}
    DB.push_subscriptions.insert_one(dict(sub))
    got, answer = [], {"status": 201}

    def post(_self, url, data=None, headers=None, **_):
        got.append(json.loads(http_ece.decrypt(data, private_key=key, auth_secret=secret, version="aes128gcm")))
        assert url == sub["endpoint"] and "vapid" in {k.lower(): v for k, v in headers.items()}["authorization"].lower()
        return SimpleNamespace(status_code=answer["status"], text="", reason="", headers={})

    monkeypatch.setattr("requests.sessions.Session.post", post)
    monkeypatch.setattr("requests.post", lambda url, **kw: post(None, url, **kw))
    yield user, f, sub, got, answer
    DB.push_subscriptions.delete_many({"user_id": user["user_id"]})


@SESSION_LOOP
async def test_a_notification_carries_a_working_link_for_that_admin(phone):
    user, f, _sub, got, _answer = phone
    assert await push.push_new_findings([f], BASE) >= 1
    mine = [g for g in got if g["title"] == f["title"]]
    assert len(mine) == 1
    finding_id, admin = await approval.link_holder(mine[0]["token"])
    assert (finding_id, admin["user_id"]) == (f["id"], user["user_id"])


@SESSION_LOOP
async def test_former_admins_get_nothing_and_dead_devices_are_forgotten(phone):
    user, f, sub, got, answer = phone
    DB.users.update_one({"user_id": user["user_id"]}, {"$set": {"role": "member"}})
    await push.push_new_findings([f], BASE)
    assert not got
    answer["status"] = 410
    await push.notify(user["user_id"], {"title": "x"}, BASE)
    assert DB.push_subscriptions.count_documents({"endpoint": sub["endpoint"]}) == 0


@pytest.mark.parametrize("url,ok", [
    ("https://fcm.googleapis.com/fcm/send/a", True), ("https://web.push.apple.com/a", True),
    ("http://fcm.googleapis.com/a", False), ("https://fcm.googleapis.com.evil.com/a", False),
    ("https://evilpush.apple.com.co/a", False), ("https://169.254.169.254/latest", False),
    ("https://u@fcm.googleapis.com/a", False), ("https://fcm.googleapis.com:8443/a", False)])
def test_only_real_push_services_are_posted_to(url, ok):
    assert push.service_ok(url) is ok


def test_push_and_decision_routes_refuse_strangers():
    with httpx.Client(base_url=API_URL, timeout=30) as c:
        assert c.get("/admin/push/key").status_code == 401
        assert c.post("/admin/push/test").status_code == 401
        assert c.post("/cron/decisions", json={"approve": ["https://example.com"]}).status_code == 401


@SESSION_LOOP
async def test_choices_from_the_claude_app_apply_once_to_pending_findings(setup):  # noqa: F811
    _c, _user, f = setup
    from lib.dedupe import clean_url
    await db.findings.update_one({"id": f["id"]}, {"$set": {"url_key": clean_url(f["source_url"])}})
    missing = f"https://example.org/{uuid.uuid4().hex}"
    assert (await apply_decisions([f["source_url"]], [f["source_url"]]))[0]["result"].startswith("skipped: both")
    first = await apply_decisions([f["source_url"], missing], [])
    assert [r["result"] for r in first] == ["published", "skipped: not on the site"]
    assert (await apply_decisions([], [f["source_url"]]))[0]["result"].startswith("skipped")
    assert DB.findings.find_one({"id": f["id"]})["status"] == "published"
    assert DB.finding_reviews.find_one({"finding_id": f["id"]})["by"] == "reply in the Claude app"


@SESSION_LOOP
async def test_fixes_and_source_comparisons_reach_only_waiting_findings(setup):  # noqa: F811
    from lib.dedupe import clean_url
    from routers.review import ClaudeEdit, ClaudeReview, apply_edits, apply_reviews
    _c, _user, f = setup
    url = f["source_url"]
    await db.findings.update_one({"id": f["id"]}, {"$set": {"url_key": clean_url(url)}})
    bad = ClaudeEdit(source_url=url, reason="try", changes={"status": "published"})
    fix = ClaudeEdit(source_url=url, reason="Wording", changes={"summary": "The source says two days."})
    assert [r["result"] for r in await apply_edits([bad, fix])] == ["skipped: a field that can't be edited", "edited"]
    review = ClaudeReview(source_url=url, review={"verdict": "safe", "note": "Matches"})
    assert (await apply_reviews([review]))[0]["result"] == "safe"
    doc = DB.findings.find_one({"id": f["id"]})
    assert (doc["status"], doc["summary"], doc["source_review"]["verdict"]) == ("pending", "The source says two days.", "safe")
    await apply_decisions([url], [])
    assert (await apply_edits([fix]))[0]["result"].startswith("skipped")
    assert (await apply_reviews([review]))[0]["result"].startswith("skipped")


def test_bulk_review_needs_an_admin():
    with httpx.Client(base_url=API_URL, timeout=30) as c:
        assert c.post("/admin/review/bulk", json={"ids": ["x"], "action": "approve"}).status_code == 401


def test_the_public_board_never_shows_the_source_comparison():
    from models.schemas import FindingPublic
    assert "source_review" not in FindingPublic.model_fields
