"""F6.2: anyone can browse published findings while the Pro gate is off, and lists come in pages.
Free: no AI call. The HTTP tests need the backend on 8001; they follow whatever PRO_GATE it runs with."""
import os
import uuid
from datetime import timedelta
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from fastapi import HTTPException
from pymongo import MongoClient
from starlette.requests import Request

from lib import members
from models.schemas import Finding, utcnow
from tests.conftest import API_URL

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")


# ---------- the setting (F6.2a) ----------

@pytest.mark.parametrize("value, on", [("", False), ("off", False), ("no", False), ("on", True), (" ON ", True),
                                       ("true", True), ("1", True)])
def test_pro_gate_setting(monkeypatch, value, on):
    monkeypatch.setenv("PRO_GATE", value)
    assert members.pro_gate_on() is on


def test_pro_gate_is_off_unless_set(monkeypatch):
    monkeypatch.delenv("PRO_GATE", raising=False)
    assert members.pro_gate_on() is False


def test_with_the_gate_off_every_member_has_access(monkeypatch):
    member = {"role": "member"}
    monkeypatch.setenv("PRO_GATE", "off")
    assert members.has_pro_access(member)
    monkeypatch.setenv("PRO_GATE", "on")
    assert not members.has_pro_access(member)
    assert members.has_pro_access({"role": "admin"})
    assert members.has_pro_access({"role": "member", "subscription": {"status": "active"}})


def _anonymous_request() -> Request:
    return Request({"type": "http", "method": "GET", "path": "/findings", "headers": [], "query_string": b""})


@SESSION_LOOP
async def test_board_access_needs_sign_in_only_when_the_gate_is_on(monkeypatch):
    monkeypatch.setenv("PRO_GATE", "off")
    assert await members.board_access(_anonymous_request()) is None
    monkeypatch.setenv("PRO_GATE", "on")
    with pytest.raises(HTTPException) as err:
        await members.board_access(_anonymous_request())
    assert err.value.status_code == 401


# ---------- the open board over HTTP ----------

@pytest.fixture(scope="module")
def shelf():
    """Seven published live findings and one pending, all with a unique tag."""
    tag = f"opentest{uuid.uuid4().hex[:8]}"
    start = utcnow() - timedelta(hours=1)
    docs = [Finding(title=f"{tag} Sample Vault card declines {i}", category="outage", severity=2, market="US",
                    region="US", companies=["Sample Vault"], summary="s", impact="i", who_affected="w",
                    product_idea="p", source_url=f"https://vault.example/{tag}/{i}", status="published",
                    found_at=start + timedelta(minutes=i), published_at=start + timedelta(minutes=i)).model_dump()
            for i in range(7)]
    docs.append(Finding(title=f"{tag} Sample Vault hidden", category="outage", severity=2, market="US", region="US",
                        summary="s", impact="i", who_affected="w", product_idea="p",
                        source_url=f"https://vault.example/{tag}/hidden").model_dump())
    DB.findings.insert_many(docs)
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        gate = anon.get("/public/config").json()["pro_gate"]
    yield {"tag": tag, "ids": [d["id"] for d in docs[:7]], "gate": gate}
    DB.findings.delete_many({"title": {"$regex": f"^{tag} "}})


def test_public_config_says_whether_the_gate_is_on(shelf):
    assert isinstance(shelf["gate"], bool)


def test_anyone_can_browse_while_the_gate_is_off(shelf):
    if shelf["gate"]:
        pytest.skip("this backend runs with PRO_GATE=on")
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        live = anon.get("/findings", params={"q": shelf["tag"]})
        assert live.status_code == 200 and live.json()["total"] == 7  # the pending one stays hidden
        assert anon.get(f"/findings/{shelf['ids'][0]}").status_code == 200
        trends = anon.get("/trends")
        assert trends.status_code == 200 and trends.json()["is_full"] is True


def test_the_board_is_for_members_when_the_gate_is_on(shelf):
    if not shelf["gate"]:
        pytest.skip("this backend runs with PRO_GATE=off")
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        assert anon.get("/findings").status_code == 401
        assert anon.get("/trends").status_code == 401


def test_results_come_in_pages_that_never_overlap(shelf):
    if shelf["gate"]:
        pytest.skip("paging is checked on the open board")
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        pages = [anon.get("/findings", params={"q": shelf["tag"], "page": n, "page_size": 3}).json() for n in (1, 2, 3)]
    assert [len(p["items"]) for p in pages] == [3, 3, 1]
    assert [p["has_more"] for p in pages] == [True, True, False]
    assert all(p["total"] == 7 and p["page_size"] == 3 for p in pages)
    seen = [f["id"] for p in pages for f in p["items"]]
    assert seen == list(reversed(shelf["ids"]))  # newest first, each once


def test_page_size_is_capped():
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        assert anon.get("/demo/findings", params={"page_size": 101}).status_code == 422
        assert anon.get("/demo/findings", params={"page": 0}).status_code == 422
        first = anon.get("/demo/findings").json()
        assert first["page"] == 1 and first["page_size"] == 50


def test_dates_are_sent_with_their_time_zone(shelf):
    """Mongo returns UTC; without a zone a browser in India read every time 5.5 hours off (found in the browser check)."""
    if shelf["gate"]:
        pytest.skip("checked on the open board")
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        item = anon.get("/findings", params={"q": shelf["tag"], "page_size": 1}).json()["items"][0]
    assert item["found_at"].endswith("Z") and item["published_at"].endswith("Z")
