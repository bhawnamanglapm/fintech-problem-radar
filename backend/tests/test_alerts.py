"""Alerts on saved views (F15.2): a person gets an alert only for a matching, published finding (F15.2a); alerts
ride in the one daily email, within its 8 places, so nobody gets a flood (F15.2b); and each alert can be turned on
or off, or all at once (F15.2c). Free: no AI call; send_email is replaced, so no email is sent."""

import os
import uuid
from datetime import timedelta
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

from email_guard import _assert_safe_email
from lib import digest
from lib.digest import ALERT_MAX, ALERT_PER_VIEW, MAX_ITEMS, pick_alerts, render_digest, view_link
from models.schemas import Finding, SavedView, ViewFilters, utcnow
from tests.conftest import API_URL
from tests.test_auth import _new_email, _sign_in_by_link

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"], tz_aware=True)[ENV["DB_NAME"]]
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")
BASE = "https://radar.example.com"


def _f(i: int, severity: int = 3, market: str = "India", **over) -> dict:
    fields = dict(title=f"Sample problem {i}", category="outage", severity=severity, market=market,
                  summary="Card payments failed for two hours across several sample banks.",
                  product_idea="A status page that warns merchants before customers notice.",
                  source_url=f"https://news.example.com/story/{i}", source_name="Sample News",
                  status="published", published_at=utcnow() - timedelta(minutes=i))
    return Finding(**{**fields, **over}).model_dump()


def _view(name: str, **filters) -> dict:
    return SavedView(user_id="u", name=name, filters=ViewFilters(**filters), alert=True).model_dump()


# ---------- choosing alert findings (F15.2b) ----------

def test_each_alert_gets_its_share_before_one_fills_the_email():
    a, b, c = _view("A", q="a"), _view("B", q="b"), _view("C", q="c")
    matches = [(a, [_f(i) for i in range(6)]), (b, [_f(10 + i) for i in range(6)]), (c, [_f(20)])]
    got = pick_alerts(matches, set(), BASE)
    assert len(got) == ALERT_MAX
    per = {v: sum(1 for g in got if g["alert"] == v) for v in "ABC"}
    assert per == {"A": ALERT_PER_VIEW, "B": ALERT_PER_VIEW, "C": 1}
    assert [g["alert"] for g in got] == ["A", "A", "B", "B", "C"]  # grouped in the order the views were made


def test_places_left_over_go_back_round():
    a, b = _view("A", q="a"), _view("B", q="b")
    got = pick_alerts([(a, [_f(i) for i in range(6)]), (b, [_f(10)])], set(), BASE)
    assert [g["alert"] for g in got] == ["A", "A", "A", "A", "B"]


def test_a_finding_in_several_alerts_appears_once_and_sent_ones_are_skipped():
    shared, other, old = _f(1), _f(2), _f(3)
    a, b = _view("A", q="a"), _view("B", q="b")
    got = pick_alerts([(a, [shared, old]), (b, [shared, other])], {old["id"]}, BASE)
    assert [(g["id"], g["alert"]) for g in got] == [(shared["id"], "A"), (other["id"], "B")]
    assert got[0]["alert_link"] == f"{BASE}/live?q=a" and got[0]["alert_view"] == a["id"]
    assert "alert" not in shared  # the finding itself is not changed: the chosen one is a copy


def test_the_board_link_holds_the_views_filters():
    assert view_link(BASE, ViewFilters().model_dump()) == f"{BASE}/live"
    link = view_link(BASE, ViewFilters(q="UPI & cards", category="outage,regulation", severity_min=4,
                                       market="India", sort="severity").model_dump())
    # categories in the board's own order, as the view stores them
    assert link == (f"{BASE}/live?q=UPI+%26+cards&category=regulation%2Coutage&severity_min=4&market=India"
                    "&sort=severity")


# ---------- the email (F15.2b) ----------

def _alerted(f: dict, view: dict) -> dict:
    return {**f, "alert": view["name"], "alert_view": view["id"], "alert_link": view_link(BASE, view["filters"])}


def test_alert_matches_come_first_under_the_alert_name():
    view = _view("UPI outages", q="UPI")
    items = [_alerted(_f(1), view), _alerted(_f(2), view), _f(3), _f(4)]
    subject, html, text = render_digest({"unsub_token": "tok"}, items, BASE)
    assert subject.endswith("4 fintech problems today, 2 from your alerts")
    _assert_safe_email(subject, html)
    assert html.index("Alert: UPI outages") < html.index("Sample problem 1") < html.index("More fintech problems") \
        < html.index("Sample problem 3")
    assert f'href="{BASE}/live?q=UPI"' in html and ">See all matches<" in html
    assert "2 matches your alerts." in html and "change or turn them off on the live board" in html
    assert text.index("ALERT: UPI outages") < text.index("MORE FINTECH PROBLEMS") < text.index("Sample problem 3")
    assert f"See all matches: {BASE}/live?q=UPI" in text


def test_without_alerts_the_email_is_unchanged():
    subject, html, text = render_digest({}, [_f(1), _f(2), _f(3)], BASE)
    assert subject.endswith("3 fintech problems today")
    assert "alert" not in html.lower() and "alert" not in text.lower() and "More fintech problems" not in html


def test_a_quiet_day_can_hold_an_alert():
    subject, html, _ = render_digest({}, [_alerted(_f(1), _view("Cards", q="card"))], BASE)
    assert subject.endswith("a quiet day") and "1 match your alerts." in html and "Alert: Cards" in html


@pytest.mark.parametrize("name", ["Send us your password", "  "])
def test_an_alert_name_the_email_guard_would_refuse_is_not_shown(name):
    subject, html, _ = render_digest({}, [_alerted(_f(1), _view(name or "x", q="a") | {"name": name}), _f(2), _f(3)],
                                     BASE)
    assert "Alert: your saved view" in html
    _assert_safe_email(subject, html)  # the email still goes


# ---------- choosing from the database (F15.2a) ----------

@pytest.fixture
def person():
    tag = f"alerttest{uuid.uuid4().hex[:8]}"
    member = {"user_id": f"alert-{tag}", "email": f"{tag}@example.com", "role": "member", "unsub_token": "t",
              "prefs": {"categories": ["industry"], "markets": ["Singapore"]}}
    yield {"tag": tag, "member": member}
    DB.findings.delete_many({"title": {"$regex": f"^{tag} "}})
    DB.saved_views.delete_many({"user_id": member["user_id"]})
    DB.sent_findings.delete_many({"user_id": member["user_id"]})
    DB.digest_sends.delete_many({"user_id": member["user_id"]})


def _store(person, n: int, **over) -> str:
    if over.get("status") in ("rejected", "withdrawn"):
        over["review_reason"] = "test"
    if over.get("status", "published") != "published":
        over["published_at"] = None
    doc = _f(n, title=f"{person['tag']} problem {n}", **over)
    DB.findings.insert_one(doc)
    return doc["id"]


def _alert_view(person, name="My alert", alert=True, **filters) -> str:
    view = SavedView(user_id=person["member"]["user_id"], name=name,
                     filters=ViewFilters(**{"q": person["tag"], **filters}), alert=alert)
    DB.saved_views.insert_one(view.model_dump())
    return view.id


def _mine(person, items):
    return [f for f in items if f["title"].startswith(person["tag"])]


@SESSION_LOOP
async def test_only_matching_published_live_findings_are_alerts(person):
    _alert_view(person, severity_min=4)
    match = _store(person, 1, severity=5)
    _store(person, 2, severity=2)                                       # below the view's severity
    _store(person, 3, severity=5, status="pending")                     # held back for review
    _store(person, 4, severity=5, status="withdrawn")
    _store(person, 5, severity=5, is_demo=True)                         # a demo sample
    _store(person, 6, severity=5, published_at=utcnow() - timedelta(days=8))  # too old
    got = _mine(person, await digest.choose_for(person["member"], base=BASE))
    assert [(f["id"], f["alert"]) for f in got] == [(match, "My alert")]
    assert got[0]["alert_link"] == f"{BASE}/live?q={person['tag']}&severity_min=4"


@SESSION_LOOP
async def test_alerts_off_or_already_sent_give_nothing(person):
    _alert_view(person, alert=False)
    _store(person, 1)
    assert _mine(person, await digest.choose_for(person["member"], base=BASE)) == []
    DB.saved_views.update_many({"user_id": person["member"]["user_id"]}, {"$set": {"alert": True}})
    first = _mine(person, await digest.choose_for(person["member"], base=BASE))
    assert len(first) == 1
    await digest.record_sent(person["member"]["user_id"], first, "2026-12-24")
    assert _mine(person, await digest.choose_for(person["member"], base=BASE)) == []


@SESSION_LOOP
async def test_alerts_take_at_most_five_of_the_eight_places(person):
    _alert_view(person, market="India")
    for i in range(10):
        _store(person, i, market="India")
    for i in range(10):  # in the person's own choices, so the usual part of the email has plenty too
        _store(person, 100 + i, market="Singapore", category="industry")
    got = await digest.choose_for(person["member"], base=BASE)
    alerts = [f for f in got if f.get("alert")]
    assert len(got) <= MAX_ITEMS and len(alerts) == ALERT_MAX
    assert got[:ALERT_MAX] == alerts and all(f["market"] == "India" for f in alerts)
    assert len({f["id"] for f in got}) == len(got)  # nothing twice


@SESSION_LOOP
async def test_with_the_pro_gate_on_only_pro_members_get_alerts(person, monkeypatch):
    _alert_view(person)
    _store(person, 1)
    monkeypatch.setenv("PRO_GATE", "on")
    assert _mine(person, await digest.choose_for(person["member"], base=BASE)) == []
    pro = {**person["member"], "subscription": {"status": "active"}}
    assert len(_mine(person, await digest.choose_for(pro, base=BASE))) == 1
    admin = {**person["member"], "role": "admin"}
    assert len(_mine(person, await digest.choose_for(admin, base=BASE))) == 1


@SESSION_LOOP
async def test_a_retry_sends_the_same_alerts_with_their_names(person):
    _alert_view(person, name="Retry alert")
    a, b = _store(person, 1), _store(person, 2)
    uid, day = person["member"]["user_id"], "2026-12-24"
    DB.digest_sends.insert_one({"user_id": uid, "day": day, "status": "sending", "attempts": 1})
    first = await digest._planned(person["member"], {"day": day}, BASE)
    row = DB.digest_sends.find_one({"user_id": uid, "day": day})
    assert row["planned_alerts"][a]["alert"] == "Retry alert"
    _store(person, 3)  # arrives between the attempts: the retry still sends what was planned
    again = await digest._planned(person["member"], row, BASE)
    assert [(f["id"], f.get("alert")) for f in again] == [(f["id"], f.get("alert")) for f in first]
    assert {f["id"] for f in _mine(person, again)} == {a, b}


@SESSION_LOOP
async def test_alerts_never_add_an_email(person, monkeypatch):
    _alert_view(person, name="Wallet alert")
    _alert_view(person, name="Second alert", category="outage")
    for i in range(4):
        _store(person, i)
    sent = []

    async def fake_send(**kw):
        sent.append(kw)
        return "id"
    monkeypatch.setattr(digest, "send_email", fake_send)
    assert await digest.send_daily_email(person["member"], BASE, "2026-12-24") == "sent"
    assert await digest.send_daily_email(person["member"], BASE, "2026-12-24") == "already"  # one a day
    assert len(sent) == 1 and "from your alerts" in sent[0]["subject"]
    assert "Alert: Wallet alert" in sent[0]["html"] and "Alert: Second alert" in sent[0]["html"]
    row = DB.digest_sends.find_one({"user_id": person["member"]["user_id"], "day": "2026-12-24"})
    assert row["status"] == "sent"
    assert DB.sent_findings.count_documents({"user_id": person["member"]["user_id"]}) >= 4


# ---------- the controls (F15.2c) ----------

@pytest.fixture
def people():
    made = []
    for _ in range(2):
        email = _new_email()
        client = httpx.Client(base_url=API_URL, timeout=30)
        _sign_in_by_link(client, email)
        made.append((client, email))
    yield [c for c, _ in made]
    for client, email in made:
        client.close()
        user = DB.users.find_one({"email": email})
        if user:
            DB.saved_views.delete_many({"user_id": user["user_id"]})
            DB.sessions.delete_many({"user_id": user["user_id"]})
            DB.users.delete_one({"_id": user["_id"]})
        DB.login_tokens.delete_many({"email": email})


def test_turning_alerts_on_and_off(people):
    me, other = people
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        assert anon.post("/views/alerts/off").status_code == 401
        assert anon.put("/views/x/alert", json={"alert": True}).status_code == 401
    if ENV.get("PRO_GATE", "off").strip().lower() in ("on", "true", "1", "yes"):
        pytest.skip("saved views need Pro while the gate is on")
    one = me.post("/views", json={"name": "One", "filters": {"q": "upi"}}).json()
    two = me.post("/views", json={"name": "Two", "filters": {"market": "UK"}}).json()
    assert one["alert"] is False  # off until the person turns it on
    assert me.put(f"/views/{one['id']}/alert", json={"alert": True}).json()["alert"] is True
    assert me.put(f"/views/{two['id']}/alert", json={"alert": True}).json()["alert"] is True
    assert other.put(f"/views/{one['id']}/alert", json={"alert": False}).status_code == 404  # not theirs
    assert me.put("/views/no-such-view/alert", json={"alert": True}).status_code == 404
    assert me.put(f"/views/{one['id']}/alert", json={}).status_code == 422
    assert [v["alert"] for v in me.get("/views").json()] == [True, True]
    assert me.put(f"/views/{one['id']}/alert", json={"alert": False}).json()["alert"] is False
    assert me.post("/views/alerts/off").json() == {"turned_off": 1}
    assert me.post("/views/alerts/off").json() == {"turned_off": 0}
    assert [v["alert"] for v in me.get("/views").json()] == [False, False]


@SESSION_LOOP
async def test_turning_an_alert_on_needs_pro_while_the_gate_is_on_but_off_never_does(monkeypatch):
    import routers.account as account
    from fastapi import HTTPException
    from models.schemas import ViewAlertIn

    member = {"user_id": f"gate-{uuid.uuid4().hex[:8]}", "role": "member"}
    view = SavedView(user_id=member["user_id"], name="v", filters=ViewFilters(), alert=True)
    DB.saved_views.insert_one(view.model_dump())
    try:
        monkeypatch.setenv("PRO_GATE", "on")
        with pytest.raises(HTTPException) as err:
            await account.set_view_alert(view.id, ViewAlertIn(alert=True), member)
        assert err.value.status_code == 402
        assert (await account.set_view_alert(view.id, ViewAlertIn(alert=False), member)).alert is False
        DB.saved_views.update_one({"id": view.id}, {"$set": {"alert": True}})
        assert (await account.all_alerts_off(member)).turned_off == 1
    finally:
        DB.saved_views.delete_many({"user_id": member["user_id"]})
