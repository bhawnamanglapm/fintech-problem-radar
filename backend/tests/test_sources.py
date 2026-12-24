"""Official sources (F3.3): the list, matching links to it, the prompts, and the sweep's link rules.
Free: the AI is replaced by a pretend one."""

import json
import os
import re
import uuid
from pathlib import Path

import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

import lib.sweep as sweep
from lib.sources import (OFFICIAL_SOURCES, PROMPT_MARKETS, is_official, pending_source_named, source_for,
                         sources_for_prompt)
from models.schemas import CATEGORIES

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
DOCS = (Path(__file__).parent.parent.parent / "docs" / "official-sources.md").read_text(encoding="utf-8")
# The database client stays tied to the first event loop it ran on, so async sweep tests share one loop.
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")
# Distinct wording per item, so the same-story check (F3.4) doesn't merge unrelated test items.
PHRASES = ["alpha bravo charlie delta", "echo foxtrot golf hotel", "india juliet kilo lima", "mike november oscar papa",
           "quebec romeo sierra tango", "uniform victor whiskey xray", "yankee zulu amber birch", "cedar dune elm fern",
           "grove heath iris jade", "kelp lotus maple nectar", "olive pine quartz reed", "sage thyme umber vine"]


# ---------- the list ----------

def test_fifteen_bodies_covering_every_market():
    assert len(OFFICIAL_SOURCES) == 15
    assert {s.market for s in OFFICIAL_SOURCES} == set(PROMPT_MARKETS)


def test_no_domain_is_listed_twice_and_domains_are_bare_hosts():
    domains = [d for s in OFFICIAL_SOURCES for d in s.domains]
    assert len(domains) == len(set(domains))
    for d in domains:
        assert re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", d) and not d.startswith("www."), d


def test_code_list_matches_the_research_document():
    for s in OFFICIAL_SOURCES:
        row = next((line for line in DOCS.splitlines() if line.startswith(f"| {s.name}")), None)
        assert row, f"{s.name} missing from docs/official-sources.md"
        for d in s.domains:
            assert f"`{d}`" in row, f"{s.name}: {d}"
        assert ("Permission needed" in row) == (s.linking == "permission_needed"), s.name


def test_rbi_mas_and_npci_wait_for_permission():
    assert {s.name for s in OFFICIAL_SOURCES if s.linking == "permission_needed"} == {
        "Reserve Bank of India", "Monetary Authority of Singapore", "National Payments Corporation of India"}


# ---------- matching links ----------

@pytest.mark.parametrize("url", [
    "https://www.fca.org.uk/news/press-releases/x", "https://handbook.fca.org.uk/handbook/PS1", "http://fca.org.uk/",
    "https://WWW.SEBI.GOV.IN/legal/circulars/x.html", "https://files.consumerfinance.gov/f/documents/x.pdf",
    "https://www.bankingsupervision.europa.eu/press/x", "https://ec.europa.eu/commission/presscorner/x",
    "https://www.prarulebook.co.uk/pra-rules/x", "https://www.fatf-gafi.org/en/publications/x.html",
    " https://www.esma.europa.eu/x ",
])
def test_official_links_are_accepted(url):
    assert is_official(url)


@pytest.mark.parametrize("url", [
    "https://fca.org.uk.example.com/x",          # look-alike host
    "https://notfca.org.uk/x",                   # different domain ending the same way
    "https://example.com/www.fca.org.uk/x",      # domain in the path
    "https://example.com/?u=https://www.fca.org.uk", "https://user@example.com/fca.org.uk",
    "https://europa.eu/x", "https://eur-lex.europa.eu/x",  # other EU sites are not on the list
    "ftp://www.fca.org.uk/x", "javascript:alert(1)//fca.org.uk", "www.fca.org.uk/x",
    "", None, 42, "https://[bad", "https://www.rbi.org.in/x", "https://www.mas.gov.sg/news/x",
])
def test_other_links_are_refused(url):
    assert not is_official(url)


def test_rbi_and_mas_links_are_recognised_but_not_allowed():
    assert source_for("https://rbidocs.rbi.org.in/rdocs/x.pdf").name == "Reserve Bank of India"
    assert source_for("https://www.mas.gov.sg/news/x").linking == "permission_needed"


def test_pending_body_named_in_companies():
    assert pending_source_named(["Example Bank", " rbi "]).name == "Reserve Bank of India"
    assert pending_source_named(["Monetary Authority of Singapore"]).market == "Singapore"
    assert pending_source_named(["FCA", "SEBI"]) is None


# ---------- prompts ----------

def test_every_category_prompt_carries_the_list():
    for c in CATEGORIES:
        prompt = sweep._category_prompt(c, "2026-12-24", "(none yet)")
        assert sources_for_prompt() in prompt
        assert "do NOT link this site yet" in prompt
        assert ("source_url MUST be a page on one of the official sites" in prompt) == (c == "regulation")


def test_prompt_list_names_every_body_and_marks_rbi_and_mas():
    text = sources_for_prompt()
    for s in OFFICIAL_SOURCES:
        assert s.name in text
    assert "Reserve Bank of India (rbi.org.in; do NOT link this site yet)" in text
    assert "Monetary Authority of Singapore (mas.gov.sg; do NOT link this site yet)" in text


# ---------- the sweep's link rules ----------

def _item(tag: str, category: str, n: int, url: str, **over) -> dict:
    base = {
        "title": f"{tag} {category} {PHRASES[n]}", "category": category, "severity": 3, "market": "UK",
        "confidence": "official", "companies": [f"Example Co {n}"], "summary": "s", "impact": "i", "who_affected": "w",
        "buyer": "b", "product_idea": "p", "product_idea_detail": "d", "existing_solutions": [],
        "source_url": url, "source_name": "Example", "published_date": "2026-12-20",
        "key_date": None, "key_date_label": None,
    }
    return {**base, **over}


@SESSION_LOOP
async def test_sweep_applies_the_link_rules(monkeypatch):
    tag = f"srctest{uuid.uuid4().hex[:8]}"
    answers = {
        "regulation": [
            _item(tag, "regulation", 1, f"https://www.fca.org.uk/{tag}/ps"),                  # official: saved
            _item(tag, "regulation", 2, f"https://news.example.com/{tag}/fca"),               # news only: skipped
            _item(tag, "regulation", 3, f"https://www.rbi.org.in/{tag}/circular", market="India",
                  companies=["Reserve Bank of India"]),                                       # RBI link: skipped
            _item(tag, "regulation", 4, f"https://news.example.com/{tag}/rbi", market="India",
                  companies=["Reserve Bank of India", "Example Bank"]),                     # RBI via news: saved
        ],
        "outage": [
            _item(tag, "outage", 1, f"https://news.example.com/{tag}/outage", confidence="reported"),  # saved
            _item(tag, "outage", 2, f"https://www.mas.gov.sg/{tag}/notice", market="Singapore"),      # skipped
        ],
    }

    async def pretend_ai(prompt: str, session_id: str) -> str:
        category = re.search(r"ONE category only: (\w+)", prompt).group(1)
        return json.dumps(answers.get(category, []))

    monkeypatch.setattr(sweep, "_ask_model", pretend_ai)
    run_id = f"sweep-{tag}"
    DB.sweeps.insert_one({"id": run_id, "status": "running", "trigger": "manual"})
    try:
        await sweep.execute_sweep(run_id)
        run = DB.sweeps.find_one({"id": run_id})
        saved = {f["title"]: f for f in DB.findings.find({"sweep_id": run_id}, {"_id": 0})}
        assert set(saved) == {f"{tag} regulation {PHRASES[1]}", f"{tag} regulation {PHRASES[4]}", f"{tag} outage {PHRASES[1]}"}
        assert saved[f"{tag} regulation {PHRASES[1]}"]["confidence"] == "official"
        assert saved[f"{tag} regulation {PHRASES[4]}"]["confidence"] == "reported"  # news link, RBI named
        reg, out = run["categories"]["regulation"], run["categories"]["outage"]
        assert (reg["found"], reg["added"], reg["skipped"]) == (4, 2, 2)
        assert (out["found"], out["added"], out["skipped"]) == (2, 1, 1)
    finally:
        DB.findings.delete_many({"sweep_id": run_id})
        DB.sweeps.delete_many({"id": run_id})
