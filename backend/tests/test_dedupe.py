"""Duplicate removal (F3.4): link keys, the free same-story check, and merging another publisher into the first
finding's extra_sources. Free: the AI is replaced by a pretend one."""

import json
import os
import re
import uuid
from datetime import timedelta
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

import lib.sweep as sweep
from lib.dedupe import clean_url, same_story, site_of, words
from models.schemas import Finding, utcnow
from tests.conftest import API_URL

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
# The database client stays tied to the first event loop it ran on, so async sweep tests share one loop.
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")

# A real-looking retelling: different headline and publisher, same company and story.
FIRST = dict(category="outage", companies=["Example Wallet"],
             title="Example Wallet UPI payments fail for hours during festive sale",
             summary="UPI payments at Example Wallet failed for about four hours during a festive sale; money was "
                     "debited but orders were not confirmed.")
RETOLD = dict(category="outage", companies=["Example Wallet"],
              title="Festive sale outage: Example Wallet users see debited money and failed orders",
              summary="Customers of Example Wallet said UPI payments failed during the festive sale, with money "
                      "debited and orders not confirmed for hours.")


# ---------- link keys (F3.4a) ----------

@pytest.mark.parametrize("a, b", [
    ("https://www.example.com/news/x?utm_source=tw&utm_medium=social", "https://example.com/news/x"),
    ("http://EXAMPLE.com/news/x/", "https://example.com/news/x"),
    ("https://example.com/news/x#comments", "https://example.com/news/x"),
    ("https://example.com:443/news/x?fbclid=abc&gclid=1&ref=home", "https://example.com/news/x"),
    ("https://example.com/a?b=2&a=1", "https://example.com/a?a=1&b=2"),
])
def test_links_that_are_the_same_page(a, b):
    assert clean_url(a) == clean_url(b) != ""


@pytest.mark.parametrize("a, b", [
    ("https://example.com/article?id=1", "https://example.com/article?id=2"),
    ("https://example.com/news/x", "https://example.org/news/x"),
    ("https://example.com/news/x", "https://news.example.com/news/x"),
    ("https://example.com:8080/x", "https://example.com/x"),
])
def test_links_that_are_different_pages(a, b):
    assert clean_url(a) != clean_url(b)


@pytest.mark.parametrize("url", ["", None, 5, "example.com/x", "ftp://example.com/x", "https://[bad", "mailto:a@b.c"])
def test_not_a_web_link_gives_an_empty_key(url):
    assert clean_url(url) == ""


def test_site_and_words():
    assert site_of("https://www.Example.com/news/x?utm_source=a") == "example.com"
    assert words("The new UPI fees and charges for wallets") == {"upi", "fee", "charge", "wallet"}


# ---------- same story (F3.4b) ----------

def test_a_retelling_with_the_same_company_matches():
    assert same_story(FIRST, RETOLD)


def test_nearly_the_same_headline_matches_without_a_company():
    a = {**FIRST, "companies": []}
    b = {**FIRST, "companies": [], "title": "Example Wallet UPI payments fail for hours in festive sale"}
    assert same_story(a, b)


def test_regulator_short_and_long_names_count_as_one():
    a = {**FIRST, "category": "regulation", "companies": ["NPCI"]}
    b = {**RETOLD, "category": "regulation", "companies": ["National Payments Corporation of India"]}
    assert same_story(a, b)


@pytest.mark.parametrize("change", [
    {"companies": ["Other Bank"]},                                     # different company
    {"category": "customer_pain"},                                     # different category
    {"found_at": utcnow() - timedelta(days=15)},                       # more than 14 days apart
])
def test_not_the_same_story(change):
    assert not same_story({**FIRST, "found_at": utcnow()}, {**RETOLD, "found_at": utcnow(), **change})


def test_unrelated_stories_about_the_same_company_do_not_match():
    other = dict(category="outage", companies=["Example Wallet"],
                 title="Example Wallet data breach exposes card details of merchants",
                 summary="A misconfigured server exposed merchant card details held by Example Wallet.")
    assert not same_story(FIRST, other)


# ---------- the sweep (F3.4c) ----------

def _item(tag: str, story: dict, url: str, source: str, **over) -> dict:
    base = {"title": f"{story['title']} {tag}", "severity": 4, "market": "India", "confidence": "reported",
            "summary": story["summary"], "impact": "i", "who_affected": "w", "buyer": "b", "product_idea": "p",
            "product_idea_detail": "d", "existing_solutions": [], "source_url": url, "source_name": source,
            "published_date": "2026-12-20", "key_date": None, "key_date_label": None,
            "category": story["category"], "companies": story["companies"]}
    return {**base, **over}


@pytest.fixture
def sweep_run(monkeypatch):
    tag = f"dedupetest{uuid.uuid4().hex[:8]}"
    run_id = f"sweep-{tag}"
    DB.sweeps.insert_one({"id": run_id, "status": "running", "trigger": "manual"})

    def plug(outage_items: list[dict]):
        async def pretend_ai(prompt: str, session_id: str) -> str:
            category = re.search(r"ONE category only: (\w+)", prompt).group(1)
            return json.dumps(outage_items if category == "outage" else [])
        monkeypatch.setattr(sweep, "_ask_model", pretend_ai)

    yield tag, run_id, plug
    DB.findings.delete_many({"title": {"$regex": tag}})
    DB.sweeps.delete_many({"id": run_id})


def _outage(run_id: str) -> dict:
    return DB.sweeps.find_one({"id": run_id})["categories"]["outage"]


@SESSION_LOOP
async def test_two_publishers_in_one_sweep_give_one_finding(sweep_run):
    tag, run_id, plug = sweep_run
    plug([_item(tag, FIRST, f"https://news-one.example/{tag}", "News One"),
          _item(tag, RETOLD, f"https://www.news-two.example/{tag}?utm_source=x", "News Two")])
    await sweep.execute_sweep(run_id)
    saved = list(DB.findings.find({"sweep_id": run_id}, {"_id": 0}))
    assert len(saved) == 1
    assert saved[0]["extra_sources"] == [{"name": "News Two", "url": f"https://www.news-two.example/{tag}?utm_source=x"}]
    assert saved[0]["url_key"] == f"news-one.example/{tag}"
    out = _outage(run_id)
    assert (out["found"], out["added"], out["merged"], out["skipped"]) == (2, 1, 1, 0)


def _store_earlier(tag: str, story: dict, url: str, age: timedelta = timedelta(days=2), extras: int = 0) -> Finding:
    fields = {**sweep._clean_item(_item(tag, story, url, "Earlier News")),
              "extra_sources": [{"name": f"Extra {i}", "url": f"https://extra{i}.example/{tag}"} for i in range(extras)]}
    f = Finding(**fields, sweep_id="earlier", is_demo=False, found_at=utcnow() - age)
    DB.findings.insert_one({**f.model_dump(), "dedupe_key": sweep._key(f.title), "url_key": clean_url(url)})
    return f


@SESSION_LOOP
async def test_a_story_already_stored_gets_the_new_publisher(sweep_run):
    tag, run_id, plug = sweep_run
    earlier = _store_earlier(tag, FIRST, f"https://news-one.example/{tag}")
    plug([_item(tag, RETOLD, f"https://news-two.example/{tag}", "News Two")])
    await sweep.execute_sweep(run_id)
    assert DB.findings.count_documents({"sweep_id": run_id}) == 0
    doc = DB.findings.find_one({"id": earlier.id})
    assert doc["extra_sources"] == [{"name": "News Two", "url": f"https://news-two.example/{tag}"}]
    assert _outage(run_id)["merged"] == 1


@SESSION_LOOP
async def test_the_same_page_with_a_tracking_code_is_skipped_not_merged(sweep_run):
    tag, run_id, plug = sweep_run
    earlier = _store_earlier(tag, FIRST, f"https://news-one.example/{tag}")
    plug([_item(tag, RETOLD, f"https://www.news-one.example/{tag}/?utm_campaign=daily#top", "News One")])
    await sweep.execute_sweep(run_id)
    assert DB.findings.find_one({"id": earlier.id})["extra_sources"] == []
    out = _outage(run_id)
    assert (out["added"], out["merged"], out["skipped"]) == (0, 0, 1)


@SESSION_LOOP
async def test_the_same_story_from_the_same_website_is_skipped(sweep_run):
    tag, run_id, plug = sweep_run
    earlier = _store_earlier(tag, FIRST, f"https://news-one.example/{tag}/first")
    plug([_item(tag, RETOLD, f"https://news-one.example/{tag}/follow-up", "News One")])
    await sweep.execute_sweep(run_id)
    assert DB.findings.find_one({"id": earlier.id})["extra_sources"] == []
    assert (_outage(run_id)["added"], _outage(run_id)["skipped"]) == (0, 1)


@SESSION_LOOP
async def test_a_match_older_than_14_days_is_a_new_finding(sweep_run):
    tag, run_id, plug = sweep_run
    _store_earlier(tag, FIRST, f"https://news-one.example/{tag}", age=timedelta(days=20))
    plug([_item(tag, RETOLD, f"https://news-two.example/{tag}", "News Two")])
    await sweep.execute_sweep(run_id)
    assert DB.findings.count_documents({"sweep_id": run_id}) == 1
    assert _outage(run_id)["merged"] == 0


@SESSION_LOOP
async def test_extra_sources_stop_at_five(sweep_run):
    tag, run_id, plug = sweep_run
    earlier = _store_earlier(tag, FIRST, f"https://news-one.example/{tag}", extras=5)
    plug([_item(tag, RETOLD, f"https://news-six.example/{tag}", "News Six")])
    await sweep.execute_sweep(run_id)
    assert len(DB.findings.find_one({"id": earlier.id})["extra_sources"]) == 5
    assert DB.findings.count_documents({"sweep_id": run_id}) == 0
    assert _outage(run_id)["skipped"] == 1


# ---------- internal keys stay internal ----------

def test_public_routes_hide_the_duplicate_keys():
    tag = f"dedupetest{uuid.uuid4().hex[:8]}"
    f = _store_earlier(tag, FIRST, f"https://news-one.example/{tag}")
    try:
        with httpx.Client(base_url=API_URL, timeout=30) as c:
            detail = c.get(f"/findings/{f.id}")
            if detail.status_code == 200:  # live findings may need sign-in; the demo route is checked below
                assert not {"url_key", "dedupe_key"} & set(detail.json())
        DB.findings.update_one({"id": f.id}, {"$set": {"is_demo": True, "status": "published", "published_at": utcnow()}})
        with httpx.Client(base_url=API_URL, timeout=30) as c:
            body = c.get(f"/demo/findings/{f.id}").json()
        assert body["id"] == f.id and not {"url_key", "dedupe_key"} & set(body)
    finally:
        DB.findings.delete_many({"id": f.id})
