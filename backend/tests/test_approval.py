"""Approve and Reject links in the review email (lib/approval.py). Free: sending is replaced, so no email goes out."""
import re
import uuid
from datetime import timedelta

import httpx
import pytest

from lib import approval
from lib.auth import token_hash
from models.schemas import Finding, utcnow
from routers.review import REVIEW_LINKS_PER_HOUR
from tests.conftest import API_URL
from tests.test_feedback import DB

SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")
BASE = "https://radar.example.com"


@pytest.fixture
def setup():
    """An admin and a pending finding that is ready to publish; a new network address, so limits start at zero."""
    tag = f"approve-{uuid.uuid4().hex[:8]}"
    user = {"user_id": tag, "email": f"{tag}@example.com", "role": "admin", "created_at": utcnow()}
    DB.users.insert_one(dict(user))
    f = Finding(title=f"{tag} refunds delayed", category="customer_pain", severity=4, market="UK", confidence="reported",
                buyer="Banks", summary="s", product_idea="p", source_url=f"https://uk.example.com/{tag}").model_dump()
    DB.findings.insert_one(dict(f))
    with httpx.Client(base_url=API_URL, timeout=30, headers={"cf-connecting-ip": tag}) as c:
        yield c, user, f
    DB.users.delete_many({"user_id": tag})
    DB.findings.delete_many({"id": f["id"]})
    DB.finding_reviews.delete_many({"finding_id": f["id"]})
    DB.review_links.delete_many({"user_id": tag})


async def _token(f, user) -> str:
    return (await approval.new_link(BASE, f["id"], user["user_id"])).split("#t=")[1]


def _status(f) -> str:
    return DB.findings.find_one({"id": f["id"]})["status"]


@SESSION_LOOP
async def test_opening_changes_nothing_and_confirming_publishes_once(setup):
    c, user, f = setup
    token = await _token(f, user)
    assert DB.review_links.count_documents({"token_hash": token}) == 0  # only the hash is stored
    page = c.post("/review-links/view", json={"token": token})
    assert page.status_code == 200 and page.json()["title"] == f["title"] and _status(f) == "pending"
    done = c.post("/review-links/decide", json={"token": token, "action": "approve"})
    assert done.status_code == 200 and done.json()["status"] == "published" and _status(f) == "published"
    entry = DB.finding_reviews.find_one({"finding_id": f["id"]})
    assert (entry["by"], entry["reason"]) == (user["email"], "Approved from the review email")
    assert c.post("/review-links/decide", json={"token": token, "action": "reject"}).status_code == 409


@SESSION_LOOP
async def test_a_rejected_finding_cannot_be_published_by_an_old_link(setup):
    c, user, f = setup
    first, second = await _token(f, user), await _token(f, user)
    assert c.post("/review-links/decide", json={"token": first, "action": "reject"}).json()["status"] == "rejected"
    assert c.post("/review-links/decide", json={"token": second, "action": "approve"}).status_code == 409
    assert _status(f) == "rejected"


@SESSION_LOOP
async def test_expired_made_up_and_former_admins_links_are_refused(setup):
    c, user, f = setup
    token = await _token(f, user)
    assert c.post("/review-links/view", json={"token": "x" * 43}).status_code == 404
    DB.users.update_one({"user_id": user["user_id"]}, {"$set": {"role": "member"}})
    assert c.post("/review-links/decide", json={"token": token, "action": "approve"}).status_code == 404
    DB.users.update_one({"user_id": user["user_id"]}, {"$set": {"role": "admin"}})
    DB.review_links.update_one({"token_hash": token_hash(token)}, {"$set": {"expires_at": utcnow() - timedelta(minutes=1)}})
    assert c.post("/review-links/decide", json={"token": token, "action": "approve"}).status_code == 404
    assert _status(f) == "pending"


def test_links_are_limited_per_address(setup):
    c, _user, _f = setup
    codes = [c.post("/review-links/view", json={"token": "x" * 43}).status_code for _ in range(REVIEW_LINKS_PER_HOUR * 2 + 1)]
    assert codes[0] == 404 and codes[-1] == 429


@SESSION_LOOP
async def test_the_email_goes_to_admins_only_when_a_batch_added_something(setup, monkeypatch):
    c, user, f = setup
    sent = []

    async def pretend_send(**kw):
        sent.append(kw)
        return "id"

    async def added(items, batch):
        return len(items)

    monkeypatch.setattr(approval, "send_email", pretend_send)
    monkeypatch.setattr(approval, "queue_findings", added)
    monkeypatch.setenv("ADMIN_EMAIL", user["email"])
    await approval.queue_and_email([], "b", BASE, "r")
    await approval.queue_and_email([1], "b", "http://localhost:3000", "r")
    assert sent == []
    await approval.queue_and_email([1], "b", BASE, "r")
    assert [m["to"] for m in sent] == [[user["email"]]] and "to review" in sent[0]["subject"]
    part = sent[0]["text"].split(f["title"])[1]
    token = re.search(r"Approve: \S+/review-link#t=(\S+)&v=approve", part)[1]
    assert f"#t={token}&amp;v=reject" in sent[0]["html"]
    assert c.post("/review-links/view", json={"token": token}).json()["title"] == f["title"]


def test_the_email_passes_the_guard_and_escapes_text():
    from email_guard import _assert_safe_email
    f = Finding(title="<b>A</b> & B", category="regulation", severity=3, summary="s", product_idea="p",
                source_url="https://uk.example.com/r").model_dump()
    subject, html, _ = approval.render([(f, f"{BASE}/review-link#t=abc")], 3, BASE)
    _assert_safe_email(subject, html)
    assert "&lt;b&gt;A&lt;/b&gt; &amp; B" in html and "2 more wait" in html
