"""One search per category (F3.2): calls, counts per category and market, retry once, a failed category
not stopping the others, and the sweep settings. The AI is replaced by a pretend one: nothing is spent."""

import json
import os
import re
import uuid
from pathlib import Path

import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

import lib.sweep as sweep
from models.schemas import CATEGORIES, Finding, SweepRun

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
# The app's database client stays tied to the first event loop it ran on, so every async test that runs a
# sweep shares one session loop (with pytest-asyncio's default, each test gets a new loop and the second fails).
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")
MARKETS = ["India", "US", "UK", "EU", "Singapore"]
# Distinct wording per item, so the same-story check (F3.4) doesn't merge unrelated test items.
PHRASES = ["alpha bravo charlie delta", "echo foxtrot golf hotel", "india juliet kilo lima", "mike november oscar papa",
           "quebec romeo sierra tango", "uniform victor whiskey xray", "yankee zulu amber birch", "cedar dune elm fern",
           "grove heath iris jade", "kelp lotus maple nectar", "olive pine quartz reed", "sage thyme umber vine"]


def _item(tag: str, category: str, n: int, market: str | None = "India", **over) -> dict:
    base = {
        "title": f"{tag} {category} {PHRASES[n % len(PHRASES)]}", "category": category, "severity": 3,
        "market": market, "confidence": "reported", "companies": [f"Example Co {n}"], "summary": "s", "impact": "i", "who_affected": "w",
        "buyer": "b", "product_idea": "p", "product_idea_detail": "d", "existing_solutions": [],
        # regulation links must be on an official site (F3.3)
        "source_url": f"https://{'www.fca.org.uk' if category == 'regulation' else 'example.com'}/{tag}/{category}/{n}",
        "source_name": "Example News",
        "published_date": "2026-12-20", "key_date": None, "key_date_label": None,
    }
    return {**base, **over}


@pytest.fixture
def run(monkeypatch):
    """A sweep id plus a way to plug in a pretend AI; everything it creates is removed afterwards."""
    tag = f"cattest{uuid.uuid4().hex[:8]}"
    run_id = f"sweep-{tag}"
    DB.sweeps.insert_one({"id": run_id, "status": "running", "trigger": "manual"})
    calls: list[tuple[str, str]] = []

    def plug(answer):  # answer(category, attempt) -> text, or raises
        async def pretend_ai(prompt: str, session_id: str) -> str:
            category = re.search(r"ONE category only: (\w+)", prompt).group(1)
            attempt = sum(c == category for c, _ in calls) + 1
            calls.append((category, prompt))
            return answer(category, attempt)
        monkeypatch.setattr(sweep, "_ask_model", pretend_ai)

    yield tag, run_id, calls, plug
    DB.findings.delete_many({"title": {"$regex": f"^{tag}"}})
    DB.sweeps.delete_many({"id": run_id})


def _sweep(run_id: str) -> dict:
    doc = DB.sweeps.find_one({"id": run_id}, {"_id": 0})
    SweepRun(**doc)  # the stored record still matches the model
    return doc


# ---------- one call per category, with counts ----------

@SESSION_LOOP
async def test_one_call_per_category_and_counts_per_market(run):
    tag, run_id, calls, plug = run

    def answer(category, attempt):
        items = [_item(tag, category, i, market=m) for i, m in enumerate(MARKETS)]
        if category == "outage":
            items.append({**_item(tag, "outage", 9, market="UK"), "category": "travel"})  # not valid
            items.append(_item(tag, "regulation", 10, market="US"))                       # wrong category
            items.append(_item(tag, "outage", 0, market="India"))                         # duplicate of item 0
            items.append(_item(tag, "outage", 11, market=None))                           # no market
        return json.dumps(items)

    plug(answer)
    await sweep.execute_sweep(run_id)
    doc = _sweep(run_id)

    assert [c for c, _ in calls] == CATEGORIES
    for category, prompt in calls:
        assert f'category must be "{category}"' in prompt
        for m in MARKETS:
            assert m in prompt
    assert doc["status"] == "completed" and doc["error"] is None
    cats = doc["categories"]
    assert set(cats) == set(CATEGORIES)
    for c in ("customer_pain", "regulation", "industry"):
        assert cats[c] | {"by_market": None} == {"status": "ok", "attempts": 1, "found": 5, "added": 5, "skipped": 0, "merged": 0, "rejected": 0, "published": 5,
                                                "error": None, "by_market": None, "usage": [], "cost_usd": 0}
        assert cats[c]["by_market"] == {m: {"found": 1, "added": 1} for m in MARKETS}
    out = cats["outage"]
    assert (out["found"], out["added"], out["skipped"]) == (9, 6, 3)
    assert out["by_market"]["Unknown"] == {"found": 1, "added": 1}
    assert out["by_market"]["India"] == {"found": 2, "added": 1}
    assert doc["found"] == sum(c["found"] for c in cats.values()) == 24
    assert doc["added"] == sum(c["added"] for c in cats.values()) == 21
    assert DB.findings.count_documents({"sweep_id": run_id}) == 21
    assert DB.findings.count_documents({"sweep_id": run_id, "category": "outage"}) == 6


@SESSION_LOOP
async def test_empty_answer_is_not_retried(run):
    tag, run_id, calls, plug = run
    plug(lambda category, attempt: "[]")
    await sweep.execute_sweep(run_id)
    doc = _sweep(run_id)
    assert len(calls) == 4 and doc["status"] == "completed" and doc["added"] == 0
    assert all(c["status"] == "ok" and c["attempts"] == 1 for c in doc["categories"].values())


# ---------- retry once, then fail just that category ----------

@SESSION_LOOP
async def test_a_category_that_fails_once_is_retried(run):
    tag, run_id, calls, plug = run

    def answer(category, attempt):
        if category == "regulation" and attempt == 1:
            raise TimeoutError("timed out")
        return json.dumps([_item(tag, category, 1)])

    plug(answer)
    await sweep.execute_sweep(run_id)
    doc = _sweep(run_id)
    assert [c for c, _ in calls].count("regulation") == 2
    assert doc["categories"]["regulation"] | {"by_market": None} == {
        "status": "ok", "attempts": 2, "found": 1, "added": 1, "skipped": 0, "merged": 0, "rejected": 0, "published": 1, "error": None, "by_market": None,
        "usage": [], "cost_usd": 0}  # the pretend AI reports no usage
    assert doc["status"] == "completed" and doc["added"] == 4


@SESSION_LOOP
async def test_unreadable_answer_counts_as_a_failure(run):
    tag, run_id, calls, plug = run
    plug(lambda category, attempt: "Sorry, I could not search today." if category == "industry"
         else json.dumps([_item(tag, category, 1)]))
    await sweep.execute_sweep(run_id)
    doc = _sweep(run_id)
    ind = doc["categories"]["industry"]
    assert ind["status"] == "failed" and ind["attempts"] == 2 and "no readable list" in ind["error"]


@SESSION_LOOP
async def test_a_failed_category_does_not_stop_the_others_and_keeps_old_findings(run):
    tag, run_id, calls, plug = run
    earlier = Finding(**sweep._clean_item(_item(tag, "outage", 99)), sweep_id="earlier-sweep", is_demo=False)
    DB.findings.insert_one(earlier.model_dump())

    def answer(category, attempt):
        if category == "outage":
            raise RuntimeError("service unavailable")
        return json.dumps([_item(tag, category, 1)])

    plug(answer)
    await sweep.execute_sweep(run_id)
    doc = _sweep(run_id)
    assert [c for c, _ in calls].count("outage") == 2
    assert doc["status"] == "completed" and doc["added"] == 3
    assert doc["categories"]["outage"]["status"] == "failed"
    assert doc["error"] == "outage failed: service unavailable"
    assert DB.findings.count_documents({"sweep_id": run_id}) == 3
    assert DB.findings.find_one({"id": earlier.id})  # the category's last good results stay on the board


@SESSION_LOOP
async def test_all_categories_failing_fails_the_sweep(run):
    tag, run_id, calls, plug = run

    def answer(category, attempt):
        raise RuntimeError("no key")

    plug(answer)
    await sweep.execute_sweep(run_id)
    doc = _sweep(run_id)
    assert len(calls) == 8 and doc["status"] == "failed" and doc["finished_at"]
    assert doc["error"].count("failed: no key") == 4


# ---------- settings ----------

def test_settings_defaults(monkeypatch):
    for name in sweep.SETTINGS:
        monkeypatch.delenv(name, raising=False)
    assert [sweep.setting(n) for n in sweep.SETTINGS] == [5, 6, 300]
    monkeypatch.delenv("AI_MODEL", raising=False)
    assert sweep.ai_model() == "claude-sonnet-5-6"


def test_settings_from_the_environment(monkeypatch):
    monkeypatch.setenv("SWEEP_SEARCHES_PER_CATEGORY", "3")
    monkeypatch.setenv("SWEEP_ITEMS_PER_CATEGORY", " 12 ")
    monkeypatch.setenv("SWEEP_TIMEOUT_SECONDS", "60")
    monkeypatch.setenv("AI_MODEL", "claude-haiku-5-5")
    assert [sweep.setting(n) for n in sweep.SETTINGS] == [3, 12, 60]
    assert sweep.ai_model() == "claude-haiku-5-5"
    assert "up to 12 distinct" in sweep._category_prompt("outage", "2026-12-24", "(none yet)")


@pytest.mark.parametrize("value", ["0", "11", "-2", "five", "2.5"])
def test_bad_settings_fall_back_to_the_default(monkeypatch, value):
    monkeypatch.setenv("SWEEP_SEARCHES_PER_CATEGORY", value)
    assert sweep.setting("SWEEP_SEARCHES_PER_CATEGORY") == 5


def test_old_sweep_records_still_load():
    old = SweepRun(**{"id": "x", "status": "completed", "trigger": "schedule", "found": 3, "added": 2})
    assert old.categories == {}
