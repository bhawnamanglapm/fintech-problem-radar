"""F5.1: a pending or withdrawn finding appears nowhere public: list, detail, recent, counts, filters, trends or
the email digest. Free: no AI call. Needs the backend on 8001."""
import os
import uuid
from datetime import timedelta
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

from lib.digest import findings_for
from models.schemas import Finding, utcnow
from tests.conftest import API_URL
from tests.test_auth import _new_email, _sign_in_by_link

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")
HIDDEN_MANY = 200  # enough to top any list or count if the filter failed


def _finding(tag: str, name: str, status: str, is_demo: bool, **over) -> dict:
    now = utcnow()
    fields = dict(title=f"{tag} {name}", category="outage", severity=3, market="UK", region=f"Shown {tag}",
                  companies=[f"Sample Shown {tag}"], summary="s", impact="i", who_affected="w", product_idea="p",
                  product_idea_detail="d", source_url=f"https://quiet.example/{tag}/{name}",
                  source_name=f"Source {tag} {name}", is_demo=is_demo, status=status, found_at=now)
    if status == "published":
        fields["published_at"] = now
    if status == "withdrawn":  # was public, then taken down
        fields.update(published_at=now, review_reason="withdrawn in a test")
    if status != "published":  # unique names that would stand out anywhere they leaked
        fields.update(region=f"Hidden {tag}", companies=[f"Sample Hidden {tag}"])
    return Finding(**{**fields, **over}).model_dump()


def _stats(c: httpx.Client) -> dict:
    s = c.get("/public/stats").json()
    return {"total": s["findings_total"], "today": s["findings_today"], "outage": s["category_counts"]["outage"],
            "sources": s["sources_scanned"]}


@pytest.fixture(scope="module")
def board():
    tag = f"statustest{uuid.uuid4().hex[:8]}"
    email = _new_email()
    later = utcnow() + timedelta(days=1)  # newer than anything else, so a leak would top /public/recent
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        before = _stats(anon)
    docs = {
        "live_published": _finding(tag, "live published", "published", False, found_at=later + timedelta(days=1),
                                   published_at=later + timedelta(days=1)),
        "live_pending": _finding(tag, "live pending", "pending", False, found_at=later),
        "live_withdrawn": _finding(tag, "live withdrawn", "withdrawn", False, found_at=later),
        "demo_published": _finding(tag, "demo published", "published", True),
        "demo_pending": _finding(tag, "demo pending", "pending", True),
        "demo_withdrawn": _finding(tag, "demo withdrawn", "withdrawn", True),
    }
    many = [_finding(tag, f"hidden {i}", "pending" if i % 2 else "withdrawn", False, found_at=later)
            for i in range(HIDDEN_MANY)]
    DB.findings.insert_many([*docs.values(), *many])
    client = httpx.Client(base_url=API_URL, timeout=30)
    try:
        _sign_in_by_link(client, email)
        DB.users.update_one({"email": email}, {"$set": {"role": "admin"}})  # admins see the live board
        yield {"tag": tag, "ids": {k: d["id"] for k, d in docs.items()}, "client": client, "before": before}
    finally:
        client.close()
        DB.findings.delete_many({"title": {"$regex": f"^{tag} "}})
        user = DB.users.find_one({"email": email})
        if user:
            DB.sessions.delete_many({"user_id": user["user_id"]})
            DB.users.delete_one({"_id": user["_id"]})
        DB.login_tokens.delete_many({"email": email})


def test_lists_show_only_the_published_one(board):
    c, tag, ids = board["client"], board["tag"], board["ids"]
    demo = c.get("/demo/findings", params={"q": tag}).json()
    assert [f["id"] for f in demo["items"]] == [ids["demo_published"]] and demo["total"] == 1
    live = c.get("/findings", params={"q": tag})
    assert live.status_code == 200, live.text
    assert [f["id"] for f in live.json()["items"]] == [ids["live_published"]] and live.json()["total"] == 1


@pytest.mark.parametrize("kind", ["pending", "withdrawn"])
def test_details_of_hidden_findings_are_not_found(board, kind):
    c, ids = board["client"], board["ids"]
    assert c.get(f"/demo/findings/{ids['demo_published']}").status_code == 200
    assert c.get(f"/findings/{ids['live_published']}").status_code == 200
    assert c.get(f"/demo/findings/{ids[f'demo_{kind}']}").status_code == 404
    assert c.get(f"/findings/{ids[f'live_{kind}']}").status_code == 404


def test_recent_headlines_leave_out_hidden_findings(board):
    shown = [f["id"] for f in board["client"].get("/public/recent").json()]
    assert board["ids"]["live_published"] in shown
    assert not {board["ids"]["live_pending"], board["ids"]["live_withdrawn"]} & set(shown)


def test_homepage_shows_three_live_findings_with_source_and_idea(board):
    """F6.1: at most three, live only (never the demo samples), each with what a visitor needs to check it."""
    recent = board["client"].get("/public/recent").json()
    assert len(recent) <= 3 and board["ids"]["demo_published"] not in [f["id"] for f in recent]
    [mine] = [f for f in recent if f["id"] == board["ids"]["live_published"]]
    assert mine["market"] == "UK" and mine["product_idea"] == "p" and mine["published_at"]
    assert mine["source_url"].startswith("https://quiet.example/") and mine["source_name"].startswith("Source ")


def test_filters_leave_out_hidden_findings(board):
    c, tag = board["client"], board["tag"]
    live = c.get("/facets", params={"demo": "false"}).json()
    demo = c.get("/facets", params={"demo": "true"}).json()
    for facets in (live, demo):
        assert f"Hidden {tag}" not in facets["regions"] and f"Sample Hidden {tag}" not in facets["brands"]
    assert f"Shown {tag}" in live["regions"] and f"Shown {tag}" in demo["regions"]


def test_trends_leave_out_hidden_findings(board):
    t = board["client"].get("/trends").json()
    assert t["is_full"] is True
    assert f"Sample Hidden {board['tag']}" not in [b["name"] for b in t["top_brands"]]
    assert f"Hidden {board['tag']}" not in [r["name"] for r in t["regions"]]


def test_counts_leave_out_hidden_findings(board):
    after = _stats(board["client"])
    grew = {k: after[k] - board["before"][k] for k in after}
    # Other test files add a few findings at the same time, so the counts are compared with the 200 hidden ones.
    assert all(n < HIDDEN_MANY for n in grew.values()), grew


@SESSION_LOOP
async def test_the_digest_takes_published_findings_by_when_they_went_public():
    tag = f"statustest{uuid.uuid4().hex[:8]}"
    now = utcnow()
    approved_later = _finding(tag, "approved later", "published", False, found_at=now - timedelta(days=3),
                              published_at=now - timedelta(hours=1))
    old = _finding(tag, "published last week", "published", False, found_at=now - timedelta(days=8),
                   published_at=now - timedelta(days=7))
    pending = _finding(tag, "pending", "pending", False, found_at=now - timedelta(hours=1))
    withdrawn = _finding(tag, "withdrawn", "withdrawn", False, found_at=now - timedelta(hours=1),
                         published_at=now - timedelta(hours=1))
    DB.findings.insert_many([approved_later, old, pending, withdrawn])
    try:
        got = await findings_for({"role": "member", "prefs": {}}, now - timedelta(days=1))
        assert [f["id"] for f in got if f["title"].startswith(tag)] == [approved_later["id"]]
    finally:
        DB.findings.delete_many({"title": {"$regex": f"^{tag} "}})
