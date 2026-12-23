"""The fintech search prompt (F3.1) and the tidy-up of the AI's answer. Free: no call to the AI is made;
the whole-sweep test replaces the AI with a canned answer."""

import json
import os
import re
import uuid
from pathlib import Path
from typing import get_args

import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

import lib.sweep as sweep
from lib.sweep import AI_FIELDS, ITEM_SCHEMA, SYSTEM_PROMPT, _clean_item
from models.schemas import CATEGORIES, Finding, Market

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
# The app's database client stays tied to the first event loop it ran on, so every async test that runs a
# sweep shares one session loop (with pytest-asyncio's default, each test gets a new loop and the second fails).
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")
PROMPT = SYSTEM_PROMPT + "\n" + ITEM_SCHEMA


def _ai_item(**over) -> dict:
    """A complete, correct item as the AI should return it."""
    base = {
        "title": "Card network outage declines online payments for two hours", "category": "outage", "severity": 4,
        "market": "UK", "confidence": "reported", "companies": ["Example Card Network"],
        "summary": "Online card payments failed for two hours.", "impact": "Merchants lost sales.",
        "who_affected": "Online merchants and shoppers.", "buyer": "Online merchants (head of payments)",
        "product_idea": "Automatic failover between card processors",
        "product_idea_detail": "Routes payments to a second processor when declines jump.",
        "existing_solutions": [{"name": "Example Router", "url": "https://example.com/router"}],
        "source_url": "https://example.com/outage", "source_name": "Example News",
        "published_date": "2026-12-20", "key_date": None, "key_date_label": None,
    }
    return {**base, **over}


# ---------- the prompt ----------

def test_prompt_names_every_category_and_market():
    for c in CATEGORIES:
        assert re.search(rf"^{c}:", SYSTEM_PROMPT, re.M), c
    for m in get_args(Market):
        assert f'"{m}"' in ITEM_SCHEMA, m


def test_each_category_has_examples_of_what_counts_and_what_does_not():
    assert SYSTEM_PROMPT.count("  Counts:") == 4
    assert SYSTEM_PROMPT.count("  Does not count:") == 4


def test_prompt_no_longer_favours_one_region():
    for old in ("South Asia", "Southeast Asia", "Latin America", "Middle East", '"region"'):
        assert old not in PROMPT, old


def test_prompt_blocks_advice_prices_and_promotion():
    rules = SYSTEM_PROMPT[SYSTEM_PROMPT.index("Never include"):].lower()
    for phrase in ("investment advice", "crypto price", "press releases", "promotional", "travel"):
        assert phrase in rules, phrase
    assert "crypto outages, hacks and scams" in rules  # your crypto decision: customer harm still counts


def test_prompt_says_leave_unknown_empty():
    assert "Never guess" in SYSTEM_PROMPT and "null or an empty list" in SYSTEM_PROMPT


def test_prompt_asks_for_every_field_the_ai_fills():
    asked = set(re.findall(r'"(\w+)":', ITEM_SCHEMA))
    # region mirrors market and extra_sources come from duplicate merging (F3.4): the app sets both
    assert AI_FIELDS - {"region", "extra_sources"} <= asked


# ---------- tidying the AI's answer ----------

def test_a_correct_item_passes_unchanged():
    item = _clean_item(_ai_item())
    f = Finding(**item, sweep_id="s")
    assert f.market == "UK" and f.region == "UK" and f.confidence == "reported"
    assert f.existing_solutions[0].url == "https://example.com/router"
    assert f.buyer == "Online merchants (head of payments)"


@pytest.mark.parametrize("field, value", [("market", "Asia"), ("market", "uk"), ("confidence", "rumour"),
                                          ("confidence", None)])
def test_a_value_outside_the_list_is_emptied(field, value):
    item = _clean_item(_ai_item(**{field: value}))
    assert item[field] is None
    Finding(**item, sweep_id="s")  # the finding is kept


def test_unknown_market_leaves_region_empty():
    assert _clean_item(_ai_item(market=None))["region"] == ""


def test_key_date_rules():
    assert _clean_item(_ai_item(key_date="2027-03-31", key_date_label="takes_effect"))["key_date_label"] == "takes_effect"
    assert _clean_item(_ai_item(key_date="2027-03-31", key_date_label="deadline"))["key_date_label"] == "other"
    for bad in ("March 2027", "2027-02-30", None):
        item = _clean_item(_ai_item(key_date=bad, key_date_label="takes_effect"))
        assert item["key_date"] is None and item["key_date_label"] is None, bad
        Finding(**item, sweep_id="s")


def test_buyer_that_is_not_text_is_emptied():
    for bad in (["banks"], "  ", 5):
        assert _clean_item(_ai_item(buyer=bad))["buyer"] is None


def test_existing_solutions_keep_only_named_links():
    raw = [{"name": "Good", "url": "https://example.com/a"}, {"name": "", "url": "https://example.com/b"},
           {"name": "No link", "url": "example.com/c"}, {"name": "Bad url type", "url": 7}, "just text",
           *[{"name": f"More {i}", "url": f"https://example.com/{i}"} for i in range(6)]]
    kept = _clean_item(_ai_item(existing_solutions=raw))["existing_solutions"]
    assert [e["name"] for e in kept] == ["Good", "More 0", "More 1", "More 2", "More 3"]
    assert _clean_item(_ai_item(existing_solutions="none"))["existing_solutions"] == []


def test_ai_cannot_fill_extra_sources():
    item = _clean_item(_ai_item(extra_sources=[{"name": "x", "url": "https://example.com"}]))
    assert item["extra_sources"] == []


# ---------- a whole sweep, with a pretend AI ----------

@SESSION_LOOP
async def test_sweep_saves_good_items_with_the_new_fields(monkeypatch):
    tag = f"prompttest{uuid.uuid4().hex[:8]}"
    good = [_ai_item(title=f"{tag} {c} story", category=c, source_url=f"https://{'www.fca.org.uk' if c == 'regulation' else 'example.com'}/{tag}/{c}",
                     market=m, confidence=conf)
            for c, m, conf in zip(CATEGORIES, ["India", "US", "EU", "Singapore"],
                                  ["user_complaint", "official", "reported", "reported"])]
    broken = _ai_item(title=f"{tag} broken", category="travel", source_url=f"https://example.com/{tag}/broken")

    calls = []

    async def pretend_ai(prompt: str, session_id: str) -> str:
        assert "South Asia" not in prompt and "Singapore" in prompt
        category = re.search(r"ONE category only: (\w+)", prompt).group(1)
        calls.append(category)
        extra = [broken] if category == "outage" else []
        return "Here you go:\n" + json.dumps([i for i in good if i["category"] == category] + extra)

    monkeypatch.setattr(sweep, "_ask_model", pretend_ai)
    run_id = f"sweep-{tag}"
    DB.sweeps.insert_one({"id": run_id, "status": "running", "trigger": "manual"})
    try:
        await sweep.execute_sweep(run_id)
        run = DB.sweeps.find_one({"id": run_id})
        assert calls == CATEGORIES  # one search per category (F3.2)
        assert run["status"] == "completed" and run["found"] == 5 and run["added"] == 4
        saved = list(DB.findings.find({"sweep_id": run_id}, {"_id": 0}))
        assert {f["category"] for f in saved} == set(CATEGORIES)
        for f in saved:
            assert f["market"] and f["region"] == f["market"] and f["confidence"] and f["buyer"]
            assert f["status"] == "published" and f["check_result"] == "passed" and f["is_demo"] is False  # F4.3
    finally:
        DB.findings.delete_many({"sweep_id": run_id})
        DB.sweeps.delete_many({"id": run_id})
