"""F8.1: the daily email holds up to 8 findings by severity with a mix of markets, never repeats one, turns
into a quiet-day note below 3, and links each finding's source and page. Free: no AI call, no email sent
(send_email is replaced in these tests)."""
import os
import uuid
from datetime import timedelta
from pathlib import Path

import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

from email_guard import _assert_safe_email
from lib import digest
from lib.digest import MAX_ITEMS, PER_MARKET, pick, render_digest, safe_items
from models.schemas import Finding, utcnow

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")
BASE = "https://radar.example.com"


def _f(i: int, severity: int = 3, market: str = "India", **over) -> dict:
    now = utcnow()
    fields = dict(title=f"Sample problem {i}", category="outage", severity=severity, market=market,
                  summary="Card payments failed for two hours across several sample banks.",
                  product_idea="A status page that warns merchants before customers notice.",
                  source_url=f"https://news.example.com/story/{i}", source_name="Sample News",
                  published_date="2026-12-20", status="published", published_at=now - timedelta(minutes=i))
    return Finding(**{**fields, **over}).model_dump()


# ---------- picking (F8.1a) ----------

def test_pick_keeps_at_most_eight_most_severe_first():
    got = pick([_f(i, severity=1 + i % 5, market=m) for i, m in enumerate(["India", "UK", "US", "EU", "Singapore"] * 3)])
    assert len(got) == MAX_ITEMS
    assert [f["severity"] for f in got] == sorted((f["severity"] for f in got), reverse=True)


def test_pick_mixes_markets_before_filling_from_one():
    india = [_f(i, severity=5, market="India") for i in range(10)]
    uk = [_f(100 + i, severity=2, market="UK") for i in range(2)]
    got = pick(india + uk)
    assert len(got) == MAX_ITEMS and sum(f["market"] == "UK" for f in got) == 2  # less severe, but still in
    assert got[-2:] == sorted(uk, key=lambda f: -f["published_at"].timestamp())


def test_one_market_alone_still_fills_the_email():
    assert len(pick([_f(i, market="India") for i in range(12)])) == MAX_ITEMS > PER_MARKET


def test_pick_with_few_keeps_them_all():
    assert len(pick([_f(1), _f(2)])) == 2


# ---------- rendering (F8.1c, F8.1d) ----------

def test_a_full_email_links_each_source_and_finding_page():
    items = [_f(i) for i in range(5)]
    subject, html, text = render_digest({"unsub_token": "tok"}, items, BASE)
    assert subject.endswith("5 fintech problems today")
    _assert_safe_email(subject, html)  # https links only, nothing that looks like phishing
    for f in items:
        assert f'href="{f["source_url"]}"' in html and f'href="{BASE}/finding/{f["id"]}"' in html
        assert f["product_idea"] in html and f["source_url"] in text and f"{BASE}/finding/{f['id']}" in text
    assert f"{BASE}/unsubscribe?token=tok" in html and "may contain errors" in html


@pytest.mark.parametrize("n", [0, 1, 2])
def test_fewer_than_three_makes_a_quiet_day_note(n):
    subject, html, _ = render_digest({}, [_f(i) for i in range(n)], BASE)
    assert subject.endswith("a quiet day") and "A quiet day" in html
    _assert_safe_email(subject, html)


def test_the_problem_is_cut_to_about_two_lines():
    long = _f(1, summary="word " * 200)
    _, html, _ = render_digest({}, [long, _f(2), _f(3)], BASE)
    assert "word " * 60 not in html and "…" in html


def test_a_source_that_is_not_https_is_named_without_a_link():
    f = _f(1, source_url="http://plain.example.com/story", source_name="Plain Daily")
    _, html, _ = render_digest({}, [f, _f(2), _f(3)], BASE)
    assert "Plain Daily" in html and "http://plain.example.com" not in html
    _assert_safe_email("s", html)


def test_link_text_never_names_another_site():
    f = _f(1, source_name="othersite.com")  # the link goes to news.example.com
    _, html, _ = render_digest({}, [f, _f(2), _f(3)], BASE)
    assert ">othersite.com<" not in html and ">Read the source<" in html
    _assert_safe_email("s", html)


def test_a_finding_that_trips_the_guard_is_left_out_not_the_email():
    risky = _f(1, summary="Fraudsters asked customers to send your password by text.")
    kept = safe_items([risky, _f(2), _f(3), _f(4)], BASE)
    assert [f["title"] for f in kept] == ["Sample problem 2", "Sample problem 3", "Sample problem 4"]


# ---------- choosing and never repeating (F8.1b) ----------

@pytest.fixture
def person():
    tag = f"dailytest{uuid.uuid4().hex[:8]}"
    member = {"user_id": f"daily-{tag}", "email": f"{tag}@example.com", "role": "member", "unsub_token": "t",
              "prefs": {"categories": ["outage"], "markets": ["Singapore"]}}  # narrow, so other tests' findings rarely mix in
    docs = [_f(i, title=f"{tag} problem {i}", market="Singapore", severity=1 + i % 5) for i in range(10)]
    docs.append(_f(50, title=f"{tag} last week", market="Singapore", published_at=utcnow() - timedelta(days=8)))
    DB.findings.insert_many(docs)
    yield {"tag": tag, "member": member, "ids": [d["id"] for d in docs]}
    DB.findings.delete_many({"title": {"$regex": f"^{tag} "}})
    DB.sent_findings.delete_many({"user_id": member["user_id"]})


def _mine(person, items):
    return [f for f in items if f["title"].startswith(person["tag"])]


@SESSION_LOOP
async def test_choose_skips_old_findings_and_ones_already_sent(person):
    first = _mine(person, await digest.choose_for(person["member"]))
    assert len(first) == MAX_ITEMS and all("last week" not in f["title"] for f in first)
    await digest.record_sent(person["member"]["user_id"], first, "2026-12-24")
    second = _mine(person, await digest.choose_for(person["member"]))
    assert len(second) == 2 and not {f["id"] for f in second} & {f["id"] for f in first}
    await digest.record_sent(person["member"]["user_id"], first, "2026-12-24")  # recording twice is harmless


@SESSION_LOOP
async def test_sending_records_what_went_and_a_test_send_does_not(person, monkeypatch):
    sent = []

    async def fake_send(**kw):
        sent.append(kw)
        return "id"
    monkeypatch.setattr(digest, "send_email", fake_send)
    assert await digest.send_digest_to(person["member"], BASE, "2026-12-24", record=False)
    assert DB.sent_findings.count_documents({"user_id": person["member"]["user_id"]}) == 0
    assert await digest.send_digest_to(person["member"], BASE, "2026-12-24")
    assert DB.sent_findings.count_documents({"user_id": person["member"]["user_id"]}) >= MAX_ITEMS
    assert sent[1]["idempotency_key"] == f"daily-{person['member']['user_id']}-2026-12-24"
    assert sent[1]["text"] and person["tag"] in sent[1]["html"]
