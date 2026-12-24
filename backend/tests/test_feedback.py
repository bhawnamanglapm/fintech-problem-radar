"""F10: the useful vote (page and email), product events without personal data, and the admin metrics.
Free: no email is sent."""
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

from lib import digest
from lib.feedback import vote_link
from lib.metrics import compute
from models.schemas import Finding, utcnow
from tests.conftest import API_URL
from tests.test_auth import _hash, _sign_in_by_link

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")
BASE = "https://radar.example.com"


def _finding(tag: str, status: str = "published") -> dict:
    doc = Finding(title=f"{tag} rule change", category="regulation", severity=3, market="UK", summary="s",
                  product_idea="p", source_url=f"https://uk.example.com/{tag}", status=status,
                  **({"review_reason": "held"} if status == "pending" else {}),
                  published_at=utcnow() if status == "published" else None).model_dump()
    DB.findings.insert_one(dict(doc))
    return doc


@pytest.fixture
def setup():
    """A signed-in member, a live published finding and a pending one; all removed afterwards."""
    tag = f"vote-{uuid.uuid4().hex[:8]}"
    email = f"{tag}@example.com"
    client = httpx.Client(base_url=API_URL, timeout=30)
    _sign_in_by_link(client, email)
    user = DB.users.find_one({"email": email}, {"_id": 0})
    live, pending = _finding(tag), _finding(f"{tag}-p", "pending")
    yield client, user, live, pending, tag
    client.close()
    DB.findings.delete_many({"title": {"$regex": f"^{tag}"}})
    DB.votes.delete_many({"user_id": user["user_id"]})
    DB.events.delete_many({"path": {"$regex": f"^/{tag}"}})
    DB.events.delete_many({"user_id": user["user_id"]})
    DB.users.delete_many({"email": email})
    DB.sessions.delete_many({"user_id": user["user_id"]})


# ---------- F10.1 votes ----------

def test_one_vote_per_person_per_finding_which_can_change(setup):
    client, user, live, pending, _ = setup
    url = f"/findings/{live['id']}/vote"
    assert client.get(url).json() == {"useful": None}
    assert client.put(url, json={"useful": True}).json() == {"useful": True}
    assert client.put(url, json={"useful": False}).json() == {"useful": False}
    assert client.get(url).json() == {"useful": False}
    rows = list(DB.votes.find({"user_id": user["user_id"]}))
    assert len(rows) == 1 and rows[0]["useful"] is False and rows[0]["source"] == "page"
    assert client.delete(url).json() == {"useful": None} and DB.votes.count_documents({"user_id": user["user_id"]}) == 0
    assert client.put(f"/findings/{pending['id']}/vote", json={"useful": True}).status_code == 404
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        assert anon.put(url, json={"useful": True}).status_code == 401


def test_an_email_vote_waits_for_confirmation(setup):
    client, user, live, _pending, _ = setup
    link = httpx.URL(vote_link(BASE, user, live["id"], True))
    p = dict(link.params)
    assert p["v"] == "yes" and link.path == "/vote"
    with httpx.Client(base_url=API_URL, timeout=30) as anon:  # the confirm page, with no sign-in
        page = anon.get("/votes/email", params={"f": p["f"], "u": p["u"], "s": p["s"]})
        assert page.status_code == 200 and page.json() == {"title": live["title"], "useful": None}
        assert DB.votes.count_documents({"user_id": user["user_id"]}) == 0  # opening the link records nothing
        r = anon.post("/votes/email", json={"f": p["f"], "u": p["u"], "s": p["s"], "useful": True})
        assert r.status_code == 200 and r.json()["useful"] is True
        assert DB.votes.find_one({"user_id": user["user_id"]})["source"] == "email"
        forged = anon.post("/votes/email", json={"f": p["f"], "u": p["u"], "s": "0" * 32, "useful": False})
        assert forged.status_code == 404
        other = anon.get("/votes/email", params={"f": "some-other-finding", "u": p["u"], "s": p["s"]})
        assert other.status_code == 404  # a signature is for one finding only
    assert client.get(f"/findings/{live['id']}/vote").json() == {"useful": True}


def test_the_email_has_vote_links_and_no_tracking():
    member = {"user_id": "u1", "unsub_token": "token-123"}
    f = Finding(id="f1", title="A rule", category="regulation", severity=3, market="UK", summary="s",
                product_idea="p", source_url="https://uk.example.com/r", status="published", published_at=utcnow()).model_dump()
    _subject, html, text = digest.render_digest(member, [f] * 3, BASE)
    yes, no = vote_link(BASE, member, "f1", True), vote_link(BASE, member, "f1", False)
    assert yes.replace("&", "&amp;") in html and no.replace("&", "&amp;") in html
    assert yes in text and no in text
    # F10.2d: no tracking pixels or tracking parameters
    assert "<img" not in html.lower() and "utm_" not in html and "utm_" not in text
    assert "Useful?" not in digest.render_digest({}, [f] * 3, BASE)[1]  # no member: no links


# ---------- F10.2 events ----------

def test_events_without_consent_cannot_be_tied_to_anyone(setup):
    client, user, _live, _pending, tag = setup
    r = client.post("/events", json={"name": "page_viewed", "path": f"/{tag}/live?q=secret+search&email=a@b.com",
                                     "visitor": "abc-123", "consent": False})
    assert r.status_code == 204
    doc = DB.events.find_one({"path": f"/{tag}/live"}, {"_id": 0})
    assert doc and set(doc) == {"name", "at", "path"}


def test_events_with_consent_carry_the_browser_and_account(setup):
    client, user, live, _pending, tag = setup
    client.post("/events", json={"name": "finding_clicked", "path": f"/{tag}/live", "finding_id": live["id"],
                                 "visitor": "abc-123", "consent": True})
    doc = DB.events.find_one({"path": f"/{tag}/live"}, {"_id": 0})
    assert (doc["visitor"], doc["user_id"], doc["finding_id"]) == ("abc-123", user["user_id"], live["id"])


@pytest.mark.parametrize("body", [{"name": "made_up"}, {"name": "page_viewed", "path": "x" * 3000}])
def test_unknown_or_oversized_events_are_refused(body):
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        assert anon.post("/events", json=body).status_code == 422


def test_odd_paths_and_ids_are_not_stored(setup):
    client, _user, _live, _pending, tag = setup
    client.post("/events", json={"name": "page_viewed", "path": f"/{tag}/someone@example.com", "visitor": "a b",
                                 "finding_id": "<script>", "consent": True})
    doc = DB.events.find({"path": "other"}).sort("at", -1).limit(1)[0]
    assert "visitor" not in doc and "finding_id" not in doc
    DB.events.delete_one({"_id": doc["_id"]})


def test_sign_in_says_whether_it_created_the_account():
    import secrets
    from datetime import timedelta
    email = f"newacct-{uuid.uuid4().hex[:8]}@example.com"
    try:
        with httpx.Client(base_url=API_URL, timeout=30) as c:
            for expected in (True, False):
                token = secrets.token_urlsafe(32)
                DB.login_tokens.insert_one({"token_hash": _hash(token), "email": email,
                                            "expires_at": datetime.now(timezone.utc) + timedelta(minutes=15)})
                assert c.post("/auth/verify", json={"token": token}).json()["new_account"] is expected
    finally:
        user = DB.users.find_one({"email": email})
        DB.users.delete_many({"email": email})
        if user:
            DB.sessions.delete_many({"user_id": user["user_id"]})


def test_deleting_an_account_removes_its_votes_and_events(setup):
    client, user, live, _pending, tag = setup
    client.put(f"/findings/{live['id']}/vote", json={"useful": True})
    client.post("/events", json={"name": "vote", "path": f"/{tag}/f", "useful": True, "visitor": "v-1", "consent": True})
    assert client.post("/me/delete", json={"confirm_email": user["email"]}).status_code == 200
    assert DB.votes.count_documents({"user_id": user["user_id"]}) == 0
    assert DB.events.count_documents({"user_id": user["user_id"]}) == 0


# ---------- F10.3 metrics ----------

def _at(day: int, hour: int = 12) -> datetime:
    return datetime(2020, 3, day, hour, tzinfo=timezone.utc)


@SESSION_LOOP
async def test_the_weekly_metrics():
    """Weeks start on Monday 2 March, 9 March and 16 March 2020: dates no other test writes to."""
    tag = f"metrics-{uuid.uuid4().hex[:8]}"
    vA, vC, uB = f"{tag}-vA", f"{tag}-vC", f"{tag}-uB"
    events = [
        {"name": "page_viewed", "at": _at(3), "path": f"/{tag}", "visitor": vA},
        {"name": "page_viewed", "at": _at(4), "path": f"/{tag}", "user_id": uB},
        {"name": "page_viewed", "at": _at(17), "path": f"/{tag}", "visitor": vA},
        {"name": "page_viewed", "at": _at(17), "path": f"/{tag}"},
        {"name": "page_viewed", "at": _at(18), "path": f"/{tag}", "visitor": vC},
    ]
    users = [
        {"user_id": f"{tag}-u1", "created_at": _at(10), "consent_log": [
            {"given": True, "at": _at(12), "source": "first screen"},
            {"given": False, "at": _at(18), "source": "unsubscribe link"}]},
        {"user_id": f"{tag}-u2", "created_at": _at(11), "consent_log": [
            {"given": False, "at": _at(11), "source": "first screen"}]},
        {"user_id": f"{tag}-u3", "created_at": _at(16), "consent_log": [{"given": True, "at": _at(17), "source": "account page"}]},
    ]
    votes = [
        {"user_id": f"{tag}-u2", "finding_id": "f1", "useful": False, "at": _at(20), "first_at": _at(20)},
        {"user_id": f"{tag}-u1", "finding_id": "f1", "useful": True, "at": _at(17), "first_at": _at(17)},
    ]
    DB.events.insert_many(events)
    DB.users.insert_many(users)
    DB.votes.insert_many(votes)
    try:
        m = await compute(weeks=2, now=_at(18))
        assert m.weeks == ["2020-03-09", "2020-03-16"]
        got = {r.key: r.values for r in m.rows}
        assert got["readers"] == [0, 2]
        assert got["return_rate"] == [0.0, None]
        assert got["page_views"] == [0, 3]
        assert got["new_accounts"] == [2, 1]
        assert got["activation"] == [50.0, 100.0]
        assert got["votes"] == [0, 2] and got["useful_rate"] == [None, 50.0]
        assert got["unsubscribes"] == [0, 1]
        assert all(r.definition for r in m.rows)
    finally:
        DB.events.delete_many({"path": f"/{tag}"})
        DB.users.delete_many({"user_id": {"$regex": f"^{tag}"}})
        DB.votes.delete_many({"user_id": {"$regex": f"^{tag}"}})


def test_only_admins_see_the_metrics(setup):
    client, *_ = setup
    assert client.get("/admin/metrics").status_code == 403
