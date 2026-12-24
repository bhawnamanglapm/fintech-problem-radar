"""F5.2: the editor's review API. Only an admin can change a finding's status or text, and every change is
recorded with who, what, when and why. Free: no AI call. Needs the backend on 8001."""
import os
import uuid
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from fastapi import HTTPException
from pymongo import MongoClient

from models.schemas import Finding, utcnow
from routers.review import _apply
from tests.conftest import API_URL
from tests.test_auth import _new_email, _sign_in_by_link

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")


def _signed_in(role: str) -> tuple[httpx.Client, str]:
    email = _new_email()
    client = httpx.Client(base_url=API_URL, timeout=30)
    _sign_in_by_link(client, email)
    DB.users.update_one({"email": email}, {"$set": {"role": role}})
    return client, email


@pytest.fixture(scope="module")
def people():
    admin, admin_email = _signed_in("admin")
    member, member_email = _signed_in("member")
    yield {"admin": admin, "admin_email": admin_email, "member": member}
    for client in (admin, member):
        client.close()
    for email in (admin_email, member_email):
        user = DB.users.find_one({"email": email})
        if user:
            DB.sessions.delete_many({"user_id": user["user_id"]})
            DB.users.delete_one({"_id": user["_id"]})
        DB.login_tokens.delete_many({"email": email})


@pytest.fixture
def item():
    """Store live findings for one test; returns a maker and cleans up the findings and their history."""
    tag = f"reviewtest{uuid.uuid4().hex[:8]}"
    made = []

    def make(status="pending", **over) -> str:
        fields = dict(title=f"{tag} Sample Ledger transfers stuck", category="outage", severity=3, market="UK",
                      confidence="reported", buyer="Payments teams", companies=["Sample Ledger"],
                      summary="Transfers were stuck for a day.", impact="i", who_affected="w", product_idea="p",
                      source_url=f"https://ledger.example/{tag}", status=status,
                      check_reasons=["sensitive: fraud (words: scam)"] if status == "pending" else [])
        if status == "published":
            fields["published_at"] = utcnow()
        f = Finding(**{**fields, **over})
        DB.findings.insert_one(f.model_dump())
        made.append(f.id)
        return f.id

    yield make
    DB.findings.delete_many({"id": {"$in": made}})
    DB.finding_reviews.delete_many({"finding_id": {"$in": made}})


def _history(fid: str) -> list[dict]:
    return list(DB.finding_reviews.find({"finding_id": fid}, {"_id": 0}).sort("at", 1))


# ---------- who may use it ----------

def test_only_an_admin_can_review(people, item):
    fid = item()
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        assert anon.get("/admin/review").status_code == 401
        assert anon.post(f"/admin/findings/{fid}/approve", json={}).status_code == 401
    member = people["member"]
    assert member.get("/admin/review").status_code == 403
    assert member.get("/admin/review/count").status_code == 403
    for action in ("approve", "reject", "withdraw"):
        assert member.post(f"/admin/findings/{fid}/{action}", json={"reason": "because"}).status_code == 403
    assert member.patch(f"/admin/findings/{fid}", json={"reason": "fix", "title": "New title"}).status_code == 403
    assert DB.findings.find_one({"id": fid})["status"] == "pending" and _history(fid) == []


# ---------- the queue ----------

def test_the_queue_lists_pending_findings_with_their_reasons(people, item):
    fid = item()
    published = item("published")
    admin = people["admin"]
    queue = admin.get("/admin/review").json()
    mine = [f for f in queue["items"] if f["id"] == fid]
    assert mine and mine[0]["check_reasons"] == ["sensitive: fraud (words: scam)"] and mine[0]["status"] == "pending"
    assert published not in [f["id"] for f in queue["items"]]
    assert queue["counts"]["pending"] >= 1 and set(queue["counts"]) == {"pending", "published", "rejected", "withdrawn"}
    assert published in [f["id"] for f in admin.get("/admin/review", params={"status": "published"}).json()["items"]]
    assert admin.get("/admin/review", params={"status": "nonsense"}).status_code == 422
    assert admin.get("/admin/review/count").json()["pending"] >= 1


# ---------- approve, reject, withdraw ----------

def test_approve_publishes_and_records_who_and_when(people, item):
    fid = item()
    admin = people["admin"]
    r = admin.post(f"/admin/findings/{fid}/approve", json={"reason": "checked the page: no scam claim"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "published" and body["published_at"] and body["reviewed_by"] == people["admin_email"]
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        gate = anon.get("/public/config").json()["pro_gate"]  # F6.2: the board is open while the gate is off
        assert anon.get(f"/findings/{fid}").status_code in ((401, 402) if gate else (200,))
    assert admin.get(f"/findings/{fid}").status_code == 200  # now public on the live board
    [entry] = _history(fid)
    assert (entry["action"], entry["by"], entry["from_status"], entry["to_status"], entry["reason"]) == (
        "approve", people["admin_email"], "pending", "published", "checked the page: no scam claim")
    assert admin.post(f"/admin/findings/{fid}/approve", json={}).status_code == 409  # already published


def test_approve_needs_market_confidence_and_buyer(people, item):
    fid = item(buyer=None, confidence=None)
    r = people["admin"].post(f"/admin/findings/{fid}/approve", json={})
    assert r.status_code == 422 and r.json()["detail"] == "Fill in confidence, buyer before publishing"
    assert DB.findings.find_one({"id": fid})["status"] == "pending" and _history(fid) == []


def test_reject_needs_a_reason_and_only_applies_to_pending(people, item):
    fid = item()
    admin = people["admin"]
    assert admin.post(f"/admin/findings/{fid}/reject", json={}).status_code == 422
    assert admin.post(f"/admin/findings/{fid}/reject", json={"reason": " "}).status_code == 422
    r = admin.post(f"/admin/findings/{fid}/reject", json={"reason": "the page says something else"})
    assert r.status_code == 200 and r.json()["status"] == "rejected"
    assert r.json()["review_reason"] == "the page says something else"
    published = item("published")
    assert admin.post(f"/admin/findings/{published}/reject", json={"reason": "nope"}).status_code == 409


def test_withdraw_takes_a_published_finding_down_and_approve_puts_it_back(people, item):
    fid = item("published")
    admin = people["admin"]
    assert admin.post(f"/admin/findings/{fid}/withdraw", json={}).status_code == 422
    r = admin.post(f"/admin/findings/{fid}/withdraw", json={"reason": "the company disputes it"})
    assert r.status_code == 200 and r.json()["status"] == "withdrawn"
    assert admin.get(f"/findings/{fid}").status_code == 404  # gone from the live board
    assert admin.post(f"/admin/findings/{fid}/approve", json={"reason": "correction checked"}).json()["status"] == "published"
    assert [e["action"] for e in _history(fid)] == ["withdraw", "approve"]
    pending = item()
    assert admin.post(f"/admin/findings/{pending}/withdraw", json={"reason": "x y z"}).status_code == 409


def test_unknown_findings_are_not_found(people):
    admin = people["admin"]
    assert admin.post("/admin/findings/no-such-id/approve", json={}).status_code == 404
    assert admin.get("/admin/findings/no-such-id").status_code == 404


# ---------- edit ----------

def test_edit_changes_only_the_given_fields_and_records_them(people, item):
    fid = item()
    admin = people["admin"]
    r = admin.patch(f"/admin/findings/{fid}", json={"reason": "tightened the title", "title": "Sample Ledger transfers held",
                                                    "market": "India", "companies": [" Sample Ledger ", ""]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert (body["title"], body["market"], body["status"]) == ("Sample Ledger transfers held", "India", "pending")
    assert "region" not in body  # market replaced region (F7.1)
    assert body["summary"] == "Transfers were stuck for a day." and body["companies"] == ["Sample Ledger"]
    [entry] = _history(fid)
    assert entry["action"] == "edit" and entry["reason"] == "tightened the title"
    assert set(entry["changes"]) == {"title", "market"}
    assert entry["changes"]["market"] == ["UK", "India"]
    detail = admin.get(f"/admin/findings/{fid}").json()
    assert detail["finding"]["title"] == "Sample Ledger transfers held" and detail["history"][0]["action"] == "edit"


def test_bad_or_empty_edits_are_refused(people, item):
    fid = item(key_date="2027-03-31", key_date_label="takes_effect")
    admin = people["admin"]
    assert admin.patch(f"/admin/findings/{fid}", json={"title": "No reason given"}).status_code == 422
    assert admin.patch(f"/admin/findings/{fid}", json={"reason": "same", "title": DB.findings.find_one(
        {"id": fid})["title"]}).status_code == 400
    bad_date = admin.patch(f"/admin/findings/{fid}", json={"reason": "date", "key_date": "2027-02-30"})
    assert bad_date.status_code == 422
    no_label = admin.patch(f"/admin/findings/{fid}", json={"reason": "date", "key_date_label": None})
    assert no_label.status_code == 422 and "key_date" in no_label.json()["detail"]
    cleared = admin.patch(f"/admin/findings/{fid}", json={"reason": "no deadline", "clear_key_date": True}).json()
    assert cleared["key_date"] is None and cleared["key_date_label"] is None
    assert [e["action"] for e in _history(fid)] == ["edit"]


@SESSION_LOOP
async def test_a_change_made_meanwhile_is_not_overwritten(item):
    fid = item()
    DB.findings.update_one({"id": fid}, {"$set": {"status": "rejected", "review_reason": "someone else"}})
    with pytest.raises(HTTPException) as exc:
        await _apply(fid, "pending", {"status": "published"})
    assert exc.value.status_code == 409 and DB.findings.find_one({"id": fid})["status"] == "rejected"


# ---------- public corrections (F5.4a) ----------

def test_editing_a_public_finding_needs_a_public_correction_note(people, item):
    fid = item("published")
    admin = people["admin"]
    r = admin.patch(f"/admin/findings/{fid}", json={"reason": "wrong figure", "summary": "Transfers were stuck for two days."})
    assert r.status_code == 422 and "correction note" in r.json()["detail"]
    note = "The summary said one day; the page says two days."
    r = admin.patch(f"/admin/findings/{fid}", json={"reason": "wrong figure", "summary": "Transfers were stuck for two days.",
                                                    "correction": note})
    assert r.status_code == 200, r.text
    assert r.json()["correction_note"] == note and r.json()["corrected_at"]
    [entry] = _history(fid)
    assert entry["changes"]["correction_note"] == [None, note] and "summary" in entry["changes"]
    public = admin.get(f"/findings/{fid}").json()
    assert public["correction_note"] == note and public["corrected_at"]
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        listed = [c for c in anon.get("/public/corrections").json() if c["id"] == fid]
    assert listed and listed[0]["correction_note"] == note and set(listed[0]) == {"id", "title", "correction_note", "corrected_at"}


def test_a_withdrawn_finding_was_public_so_it_needs_a_note_too(people, item):
    fid = item("published")
    admin = people["admin"]
    admin.post(f"/admin/findings/{fid}/withdraw", json={"reason": "disputed"})
    assert admin.patch(f"/admin/findings/{fid}", json={"reason": "fix", "title": "Sample Ledger transfers delayed"}).status_code == 422
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        assert fid not in [c["id"] for c in anon.get("/public/corrections").json()]  # withdrawn: never public


# ---------- reporting an error (F5.4c) ----------

@pytest.fixture
def no_report_limits():
    DB.auth_hits.delete_many({"id": {"$regex": "^report-ip:"}})
    yield
    DB.auth_hits.delete_many({"id": {"$regex": "^report-ip:"}})


def test_readers_can_report_an_error_and_editors_resolve_it(people, item, no_report_limits):
    fid = item("published")
    pending = item()
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        assert anon.post(f"/findings/{fid}/report", json={"message": "short"}).status_code == 422
        assert anon.post(f"/findings/{pending}/report", json={"message": "This is not what the page says."}).status_code == 404
        r = anon.post(f"/findings/{fid}/report", json={"message": "The page says two days, not one.", "email": "reader@example.com"})
        assert r.status_code == 201 and r.json() == {"received": True}
    try:
        admin = people["admin"]
        assert admin.get("/admin/review/count").json()["reports"] >= 1
        mine = [x for x in admin.get("/admin/reports").json() if x["finding_id"] == fid]
        assert len(mine) == 1 and mine[0]["finding_title"].endswith("Sample Ledger transfers stuck")
        assert mine[0]["email"] == "reader@example.com" and mine[0]["status"] == "open"
        assert admin.get(f"/admin/findings/{fid}").json()["reports"][0]["message"] == "The page says two days, not one."
        assert people["member"].get("/admin/reports").status_code == 403
        done = admin.post(f"/admin/reports/{mine[0]['id']}/resolve", json={"note": "corrected the summary"})
        assert done.status_code == 200 and done.json()["status"] == "resolved" and done.json()["resolved_by"] == people["admin_email"]
        assert admin.post(f"/admin/reports/{mine[0]['id']}/resolve", json={}).status_code == 409
        assert admin.post("/admin/reports/no-such-report/resolve", json={}).status_code == 404
        assert fid in [x["finding_id"] for x in admin.get("/admin/reports", params={"status": "resolved"}).json()]
    finally:
        DB.error_reports.delete_many({"finding_id": fid})


def test_error_reports_are_rate_limited(item, no_report_limits):
    fid = item("published")
    try:
        with httpx.Client(base_url=API_URL, timeout=30) as anon:
            codes = [anon.post(f"/findings/{fid}/report", json={"message": f"Report number {i} about this."}).status_code
                     for i in range(6)]
        assert codes == [201] * 5 + [429]
    finally:
        DB.error_reports.delete_many({"finding_id": fid})
