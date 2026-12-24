"""F7.2: a member's chosen markets and categories decide what their email holds, free or Pro.
Free: no AI call and no email sent. The HTTP test needs the backend on 8001."""
import os
import uuid
from datetime import timedelta
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from fastapi import HTTPException
from pydantic import ValidationError
from pymongo import MongoClient

from lib.digest import findings_for
from models.schemas import CATEGORIES, CHOOSABLE_MARKETS, Finding, Prefs, utcnow
from routers.account import update_prefs
from tests.conftest import API_URL
from tests.test_auth import _sign_in_by_link

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")


# ---------- the setting (F7.2a) ----------

def test_everyone_starts_with_every_category_and_all_five_markets():
    p = Prefs()
    assert p.categories == CATEGORIES and p.markets == CHOOSABLE_MARKETS == ["India", "US", "UK", "EU", "Singapore"]


def test_an_account_saved_before_markets_gets_all_five():
    assert Prefs(**{"digest_per_day": 1, "categories": ["outage"], "email_on": True}).markets == CHOOSABLE_MARKETS


def test_choices_are_kept_in_order_without_repeats():
    p = Prefs(categories=["outage", "regulation", "outage"], markets=["UK", "India", "UK"])
    assert (p.categories, p.markets) == (["regulation", "outage"], ["India", "UK"])


@pytest.mark.parametrize("market", ["Global", "Asia", "india"])
def test_only_the_five_markets_can_be_chosen(market):
    with pytest.raises(ValidationError):
        Prefs(markets=[market])


# ---------- who may choose (F7.2b) ----------

def _free_member() -> dict:
    return {"user_id": f"prefs-test-{uuid.uuid4().hex[:8]}", "role": "member", "email": ""}


@SESSION_LOOP
async def test_a_free_member_may_choose_categories_and_markets(monkeypatch):
    monkeypatch.setenv("PRO_GATE", "on")  # so this member is not Pro
    me = await update_prefs(Prefs(categories=["outage"], markets=["India"]), _free_member())
    assert (me.is_pro, me.prefs.categories, me.prefs.markets) == (False, ["outage"], ["India"])


@SESSION_LOOP
async def test_more_than_one_email_a_day_is_still_pro(monkeypatch):
    monkeypatch.setenv("PRO_GATE", "on")
    with pytest.raises(HTTPException) as err:
        await update_prefs(Prefs(digest_per_day=2), _free_member())
    assert err.value.status_code == 402


@SESSION_LOOP
@pytest.mark.parametrize("prefs, says", [(Prefs(markets=[]), "market"), (Prefs(categories=[]), "category")])
async def test_at_least_one_of_each_is_needed(prefs, says):
    with pytest.raises(HTTPException) as err:
        await update_prefs(prefs, _free_member())
    assert err.value.status_code == 422 and says in err.value.detail


def test_markets_are_saved_and_read_back():
    email = f"prefs-test-{uuid.uuid4().hex[:10]}@example.com"
    try:
        with httpx.Client(base_url=API_URL, timeout=30) as c:
            _sign_in_by_link(c, email)
            assert c.get("/me").json()["prefs"]["markets"] == CHOOSABLE_MARKETS
            r = c.put("/me/prefs", json={"digest_per_day": 1, "categories": ["regulation"], "markets": ["UK", "EU"],
                                         "email_on": True})
            assert r.status_code == 200, r.text
            assert c.get("/me").json()["prefs"]["markets"] == ["UK", "EU"]
            bad = c.put("/me/prefs", json={"digest_per_day": 1, "categories": ["regulation"], "markets": ["Global"],
                                           "email_on": True})
            assert bad.status_code == 422
    finally:
        user = DB.users.find_one({"email": email})
        if user:
            DB.sessions.delete_many({"user_id": user["user_id"]})
            DB.users.delete_one({"_id": user["_id"]})
        DB.login_tokens.delete_many({"email": email})


# ---------- the email follows the choices ----------

ROWS = [("outage", "India"), ("regulation", "India"), ("outage", "UK"), ("outage", "Global"), ("industry", "US")]


@pytest.fixture
def published():
    tag = f"prefstest{uuid.uuid4().hex[:8]}"
    now = utcnow()
    docs = [Finding(title=f"{tag} {cat} in {market}", category=cat, severity=3, market=market, summary="s",
                    product_idea="p", source_url=f"https://prefs.example/{tag}/{i}", status="published",
                    found_at=now, published_at=now - timedelta(minutes=5)).model_dump()
            for i, (cat, market) in enumerate(ROWS)]
    DB.findings.insert_many(docs)
    yield tag
    DB.findings.delete_many({"title": {"$regex": f"^{tag} "}})


async def _mine(tag: str, member: dict) -> set[str]:
    got = await findings_for(member, utcnow() - timedelta(hours=1))
    return {f["title"].removeprefix(tag + " ") for f in got if f["title"].startswith(tag)}


@SESSION_LOOP
async def test_default_choices_leave_nothing_out(published):
    assert len(await _mine(published, {"role": "member", "prefs": {}})) == len(ROWS)


@SESSION_LOOP
@pytest.mark.parametrize("gate", ["on", "off"])
async def test_the_email_holds_only_the_chosen_markets_and_categories(published, monkeypatch, gate):
    monkeypatch.setenv("PRO_GATE", gate)  # free members' choices count too
    member = {"role": "member", "prefs": {"categories": ["outage"], "markets": ["India"]}}
    assert await _mine(published, member) == {"outage in India", "outage in Global"}


@SESSION_LOOP
async def test_a_damaged_setting_does_not_stop_the_email(published):
    member = {"role": "member", "prefs": {"categories": ["traveler_pain"], "markets": ["Mars"]}}
    assert len(await _mine(published, member)) == len(ROWS)
