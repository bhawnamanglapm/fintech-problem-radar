"""Saved findings (F15.1): a signed-in person can save, list and remove findings; only published ones can be saved
and shown, the live board's Pro rule applies, and deleting the account removes them. Free: no AI call, no email."""

import os
import uuid
from datetime import timedelta
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from fastapi import HTTPException
from pymongo import MongoClient

import routers.account as account
from lib.account_data import delete_member
from models.schemas import Finding, utcnow
from tests.conftest import API_URL
from tests.test_auth import _new_email, _sign_in_by_link

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"], tz_aware=True)[ENV["DB_NAME"]]
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")


@pytest.fixture
def tagged():
    tag = f"savetest{uuid.uuid4().hex[:8]}"
    yield tag
    ids = [d["id"] for d in DB.findings.find({"title": {"$regex": tag}}, {"id": 1})]
    DB.saved_findings.delete_many({"$or": [{"finding_id": {"$in": ids}}, {"user_id": {"$regex": tag}}]})
    DB.findings.delete_many({"id": {"$in": ids}})


def _store(title, *, status="published", is_demo=False, hours_ago=0.0) -> str:
    fields = dict(title=title, category="outage", severity=3, market="India", companies=["Sample Bank"],
                  summary=f"{title}.", product_idea="p", source_url=f"https://example.com/{uuid.uuid4().hex}",
                  status=status, is_demo=is_demo, found_at=utcnow() - timedelta(hours=hours_ago))
    if status == "published":
        fields["published_at"] = fields["found_at"]
    if status in ("rejected", "withdrawn"):
        fields["review_reason"] = "test"
    f = Finding(**fields)
    DB.findings.insert_one(f.model_dump())
    return f.id


def _person() -> tuple[httpx.Client, str]:
    email = _new_email()
    client = httpx.Client(base_url=API_URL, timeout=30)
    _sign_in_by_link(client, email)
    return client, email


@pytest.fixture
def two_people():
    made = [_person(), _person()]
    yield [c for c, _ in made]
    for client, email in made:
        client.close()
        user = DB.users.find_one({"email": email})
        if user:
            DB.saved_findings.delete_many({"user_id": user["user_id"]})
            DB.sessions.delete_many({"user_id": user["user_id"]})
            DB.users.delete_one({"_id": user["_id"]})
        DB.login_tokens.delete_many({"email": email})


def _ids(client) -> list[str]:
    return [i["finding"]["id"] for i in client.get("/saved").json()["items"]]


def test_saving_needs_sign_in(tagged):
    fid = _store(f"{tagged} one")
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        assert anon.get("/saved").status_code == 401
        assert anon.get(f"/saved/{fid}").status_code == 401
        assert anon.put(f"/saved/{fid}").status_code == 401
        assert anon.delete(f"/saved/{fid}").status_code == 401
    assert DB.saved_findings.count_documents({"finding_id": fid}) == 0


def test_save_list_and_remove(tagged, two_people):
    me, other = two_people
    older = _store(f"{tagged} older", hours_ago=2)
    demo = _store(f"{tagged} demo", is_demo=True)
    assert me.get(f"/saved/{older}").json() == {"finding_id": older, "saved": False}
    assert me.put(f"/saved/{older}").json() == {"finding_id": older, "saved": True}
    assert me.put(f"/saved/{demo}").json()["saved"] is True
    assert me.put(f"/saved/{older}").status_code == 200  # saving twice keeps one
    assert me.get(f"/saved/{older}").json()["saved"] is True

    body = me.get("/saved").json()
    assert [i["finding"]["id"] for i in body["items"]] == [demo, older]  # most recently saved first
    assert body["unavailable"] == 0 and body["items"][0]["finding"]["is_demo"] is True
    assert "status" not in body["items"][0]["finding"]  # readers never get the editor's fields
    assert other.get("/saved").json() == {"items": [], "unavailable": 0}  # one person's list is theirs alone

    assert me.delete(f"/saved/{older}").json() == {"finding_id": older, "saved": False}
    assert me.delete(f"/saved/{older}").status_code == 200  # removing twice is fine
    assert _ids(me) == [demo]
    assert DB.saved_findings.count_documents({"finding_id": older}) == 0


def test_only_published_findings_can_be_saved_or_shown(tagged, two_people):
    me, _ = two_people
    for status in ("pending", "rejected", "withdrawn"):
        assert me.put(f"/saved/{_store(f'{tagged} {status}', status=status)}").status_code == 404
    assert me.put("/saved/no-such-finding").status_code == 404
    later_withdrawn = _store(f"{tagged} later withdrawn")
    me.put(f"/saved/{later_withdrawn}")
    DB.findings.update_one({"id": later_withdrawn}, {"$set": {"status": "withdrawn", "review_reason": "test"}})
    body = me.get("/saved").json()
    assert body == {"items": [], "unavailable": 1}
    assert me.delete(f"/saved/{later_withdrawn}").json()["saved"] is False  # still removable
    assert me.get("/saved").json() == {"items": [], "unavailable": 0}

    kept, gone = _store(f"{tagged} kept"), _store(f"{tagged} gone")
    me.put(f"/saved/{kept}")
    me.put(f"/saved/{gone}")
    DB.findings.update_one({"id": gone}, {"$set": {"status": "withdrawn", "review_reason": "test"}})
    assert me.post("/saved/clear-withdrawn").json() == {"removed": 1}
    assert me.get("/saved").json()["unavailable"] == 0 and _ids(me) == [kept]
    assert me.post("/saved/clear-withdrawn").json() == {"removed": 0}


# ---------- the Pro rule and the limit, called in this process ----------

@SESSION_LOOP
async def test_with_the_pro_gate_on_live_findings_need_pro(tagged, monkeypatch):
    live, demo = _store(f"{tagged} live"), _store(f"{tagged} demo", is_demo=True)
    member = {"user_id": f"user-{tagged}", "role": "member"}
    DB.saved_findings.insert_many([{"user_id": member["user_id"], "finding_id": fid, "saved_at": utcnow()}
                                   for fid in (live, demo)])
    monkeypatch.setenv("PRO_GATE", "on")
    with pytest.raises(HTTPException) as err:
        await account.save_finding(live, member)
    assert err.value.status_code == 402
    assert (await account.save_finding(demo, member)).saved is True
    listed = await account.list_saved(member)
    assert [i.finding.id for i in listed.items] == [demo] and listed.unavailable == 1
    pro = {**member, "subscription": {"status": "active"}}
    assert {i.finding.id for i in (await account.list_saved(pro)).items} == {live, demo}
    monkeypatch.setenv("PRO_GATE", "off")
    assert len((await account.list_saved(member)).items) == 2


@SESSION_LOOP
async def test_there_is_a_limit(tagged, monkeypatch):
    member = {"user_id": f"user-{tagged}", "role": "member"}
    a, b, c = (_store(f"{tagged} {n}") for n in "abc")
    monkeypatch.setattr(account, "SAVED_MAX", 2)
    await account.save_finding(a, member)
    await account.save_finding(b, member)
    await account.save_finding(a, member)  # already saved: no new row, so the limit doesn't apply
    with pytest.raises(HTTPException) as err:
        await account.save_finding(c, member)
    assert err.value.status_code == 400 and "up to 2" in err.value.detail


@SESSION_LOOP
async def test_deleting_the_account_removes_saved_findings(tagged):
    uid = f"user-{tagged}"
    DB.saved_findings.insert_one({"user_id": uid, "finding_id": _store(f"{tagged} x"), "saved_at": utcnow()})
    counts = await delete_member({"user_id": uid, "email": ""})
    assert counts["saved_findings"] == 1 and DB.saved_findings.count_documents({"user_id": uid}) == 0
