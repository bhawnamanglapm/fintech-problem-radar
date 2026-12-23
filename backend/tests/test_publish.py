"""F4.3: sensitive claims (fraud, breach, insolvency, misconduct) about a named company never publish
automatically, and a finding goes live only when every check passed and its required fields are filled."""
import json
import os
import re
import uuid
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

import lib.checks as checks
import lib.sweep as sweep
from lib.checks import (CLAIM_SYSTEM, ClaimReport, ClaimResult, SourceResult, check_claims, publish_decision,
                        sensitive_words)
from models.schemas import ClaimCheck, Finding, SourceCheck, utcnow
from tests.conftest import API_URL
from tests.test_dedupe import _item

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")


# ---------- the word list ----------

def _words(title="", summary="", impact="", companies=("Sample Ledger",)):
    return sensitive_words({"title": title, "summary": summary, "impact": impact, "companies": list(companies)})


@pytest.mark.parametrize("kind, text", [
    ("fraud", "Sample Ledger customers lost money to a scam"),
    ("fraud", "Police probe fraud at Sample Ledger"),
    ("fraud", "Sample Ledger founder accused of embezzlement"),
    ("breach", "Sample Ledger data breach exposes card numbers"),
    ("breach", "Sample Ledger hacked; accounts drained"),
    ("breach", "Customer records leaked from Sample Ledger"),
    ("insolvency", "Sample Ledger files for bankruptcy"),
    ("insolvency", "Sample Ledger goes into administration"),
    ("insolvency", "Sample Ledger is insolvent, its lawyers say"),
    ("misconduct", "Sample Ledger fined £2m by the regulator"),
    ("misconduct", "Regulator takes enforcement action against Sample Ledger"),
    ("misconduct", "Sample Ledger mis-sold insurance to borrowers"),
    ("misconduct", "Sample Ledger sued by customers over hidden fees"),
    ("misconduct", "Sample Ledger failed its money laundering checks"),
])
@pytest.mark.parametrize("where", ["title", "summary", "impact"])
def test_each_sensitive_type_is_found_in_each_field(kind, text, where):
    assert kind in _words(**{where: text})


def test_the_words_that_matched_are_kept():
    assert _words(title="Sample Ledger fined after a data breach") == {"breach": ["breach"], "misconduct": ["fined"]}


def test_a_story_about_no_company_is_not_flagged():
    assert _words(title="Regulator fines firms for mis-selling", companies=()) == {}
    assert _words(title="Regulator fines firms for mis-selling", companies=("FCA", "Financial Conduct Authority")) == {}
    assert _words(title="RBI fines banks", companies=("Reserve Bank of India",)) == {}


def test_innocent_words_are_not_flagged():
    assert _words(title="Sample Ledger fine-tunes its app", summary="A fine balance between speed and checks.") == {}
    assert _words(title="Sample Ledger payments slow at month end", impact="Shoppers waited longer.") == {}


def test_a_known_false_alarm_only_sends_the_item_to_review():
    # "breached a record" is not a data breach, but the word list can't tell. The cost is an editor's look.
    assert _words(title="Sample Ledger volumes breached a record") == {"breach": ["breached"]}


# ---------- the decision ----------

QUIET_STORY = dict(category="outage", companies=["Sample Ledger"], title="Sample Ledger payments slow at month end",
                   summary="s")


def _finding(**over) -> Finding:
    fields = sweep._clean_item(_item("", QUIET_STORY, "https://x.example/a", "X", buyer="Merchants"))
    fields = {**fields, "title": QUIET_STORY["title"],
              "source_check": SourceCheck(outcome="passed", reason="page opened"),
              "claim_check": ClaimCheck(outcome="passed", reason="every checked claim is on the page")}
    return Finding(**{**fields, **over})


def test_a_finding_that_passed_everything_is_published():
    d = publish_decision(_finding())
    assert (d.outcome, d.reasons, d.sensitive) == ("passed", [], None)


@pytest.mark.parametrize("over, reason", [
    ({"source_check": SourceCheck(outcome="review", reason="no publication date on the page")},
     "source check: no publication date on the page"),
    ({"source_check": None}, "source check: not run"),
    ({"claim_check": ClaimCheck(outcome="review", reason="unsupported: summary: 'x' (y)")},
     "claim check: unsupported: summary: 'x' (y)"),
    ({"claim_check": None}, "claim check: not run"),
    ({"claim_check": ClaimCheck(outcome="review", reason="not run: no page text to compare")},
     "claim check: not run: no page text to compare"),
    ({"claim_check": ClaimCheck(outcome="passed", reason="ok", sensitive=["fraud"])}, "sensitive: fraud (AI)"),
    ({"title": "Sample Ledger fined by the regulator"}, "sensitive: misconduct (words: fined)"),
    ({"market": None}, "missing: market"),
    ({"confidence": None}, "missing: confidence"),
    ({"buyer": "  "}, "missing: buyer"),
])
def test_each_failed_check_alone_sends_the_finding_to_review(over, reason):
    d = publish_decision(_finding(**over))
    assert d.outcome == "review" and d.reasons == [reason]


def test_every_reason_is_listed():
    d = publish_decision(_finding(title="Sample Ledger hacked", market=None, buyer=None,
                                  claim_check=ClaimCheck(outcome="passed", reason="ok", sensitive=["breach", "fraud"])))
    assert d.reasons == ["sensitive: fraud, breach (AI, words: hacked)", "missing: market, buyer"]
    assert d.sensitive.model_dump() == {"types": ["fraud", "breach"], "found_by": ["ai", "words"], "words": ["hacked"]}


# ---------- the claim-check AI ----------

def test_the_prompt_names_the_four_types():
    for kind in ("fraud", "breach", "insolvency", "misconduct"):
        assert f'"{kind}"' in CLAIM_SYSTEM
    assert "List them even when the page supports them; this is about the topic, not accuracy." in " ".join(CLAIM_SYSTEM.split())
    assert "sensitive" in ClaimReport.model_json_schema()["required"]


async def test_the_ais_sensitive_list_is_returned(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

    async def pretend_ask(prompt, model):
        return ClaimReport(verdict="supported", problems=[], sensitive=["misconduct", "misconduct"])
    monkeypatch.setattr(checks, "_ask_claims", pretend_ask)
    r = await check_claims({"title": "t", "companies": ["Sample Ledger"]}, "page text", "https://x.example/a")
    assert (r.outcome, r.sensitive) == ("passed", ["misconduct"])


# ---------- the sweep ----------

PLAIN = dict(category="outage", companies=["Sample Mint"], title="Sample Mint transfers delayed past cut-off",
             summary="Same-day transfers from Sample Mint arrived the next morning after a batch ran late.")
SCAM = dict(category="outage", companies=["Sample Coin"], title="Sample Coin wallets drained in phishing scam",
            summary="Holders of Sample Coin wallets lost funds to a scam site posing as the support desk.")
QUIET = dict(category="outage", companies=["Sample Ledger"], title="Sample Ledger statements missing for a week",
             summary="Monthly statements from Sample Ledger did not appear in the app for seven days.")
TAGGED = dict(category="outage", companies=["Sample Purse"], title="Sample Purse card top-ups stuck as pending",
              summary="Top-ups to Sample Purse prepaid cards sat as pending for two days before clearing.")
PASSED = SourceResult("passed", "page opened", 200, "2026-12-22", None, "page text")
CLEAN = ClaimResult("passed", "every checked claim is on the page", [], "claude-haiku-5-5")


@pytest.fixture
def sweep_run(monkeypatch):
    tag = f"publishtest{uuid.uuid4().hex[:8]}"
    run_id = f"sweep-{tag}"
    DB.sweeps.insert_one({"id": run_id, "status": "running", "trigger": "manual"})

    def plug(outage_items, sources: dict[str, SourceResult], claims: dict[str, ClaimResult]):
        async def pretend_ai(prompt, session_id):
            category = re.search(r"ONE category only: (\w+)", prompt).group(1)
            return json.dumps(outage_items if category == "outage" else [])

        async def pretend_source(url, ai_date, today, **kw):
            return sources.get(url.rsplit("/", 1)[-1], PASSED)

        async def pretend_claims(finding, text, url):
            return claims.get(url.rsplit("/", 1)[-1], CLEAN)
        monkeypatch.setattr(sweep, "_ask_model", pretend_ai)
        monkeypatch.setattr(sweep, "check_source", pretend_source)
        monkeypatch.setattr(sweep, "check_claims", pretend_claims)

    yield tag, run_id, plug
    DB.findings.delete_many({"title": {"$regex": tag}})
    DB.sweeps.delete_many({"id": run_id})


def _saved(run_id):
    return {d["source_url"].rsplit("/", 1)[-1]: d for d in DB.findings.find({"sweep_id": run_id}, {"_id": 0})}


@SESSION_LOOP
async def test_the_sweep_publishes_only_what_passes_every_check(sweep_run):
    tag, run_id, plug = sweep_run
    plug([_item(tag, PLAIN, f"https://one.example/{tag}-plain", "One"),
          _item(tag, SCAM, f"https://two.example/{tag}-scam", "Two"),
          _item(tag, QUIET, f"https://three.example/{tag}-pdf", "Three"),
          _item(tag, TAGGED, f"https://four.example/{tag}-ai", "Four")],
         {f"{tag}-pdf": SourceResult("review", "not a web page (application/pdf)", 200)},
         {f"{tag}-ai": ClaimResult("passed", "every checked claim is on the page", [], "claude-haiku-5-5",
                                   ["insolvency"])})
    await sweep.execute_sweep(run_id)
    saved = _saved(run_id)
    plain, scam, pdf, ai = (saved[f"{tag}-{k}"] for k in ("plain", "scam", "pdf", "ai"))

    assert (plain["status"], plain["check_result"], plain["check_reasons"]) == ("published", "passed", [])
    assert plain["published_at"] is not None and plain["sensitive"] is None

    assert (scam["status"], scam["check_result"], scam["published_at"]) == ("pending", "review", None)
    assert scam["check_reasons"] == ["sensitive: fraud (words: scam)"]
    assert scam["sensitive"] == {"types": ["fraud"], "found_by": ["words"], "words": ["scam"]}

    assert pdf["status"] == "pending"  # no page text, so the claim check never ran (F4.3c)
    assert pdf["check_reasons"] == ["source check: not a web page (application/pdf)",
                                    "claim check: not run: no page text to compare; check the claims by hand"]

    assert ai["status"] == "pending" and ai["check_reasons"] == ["sensitive: insolvency (AI)"]
    assert ai["claim_check"]["sensitive"] == ["insolvency"]

    run = DB.sweeps.find_one({"id": run_id})["categories"]["outage"]
    assert (run["added"], run["published"]) == (4, 1)


@SESSION_LOOP
async def test_a_broken_decision_leaves_the_finding_pending(sweep_run, monkeypatch):
    tag, run_id, plug = sweep_run
    plug([_item(tag, PLAIN, f"https://one.example/{tag}-x", "One")], {}, {})

    def broken(finding):
        raise RuntimeError("bug")
    monkeypatch.setattr(sweep, "publish_decision", broken)
    await sweep.execute_sweep(run_id)
    doc = DB.findings.find_one({"sweep_id": run_id})
    assert (doc["status"], doc["check_result"], doc["published_at"]) == ("pending", "review", None)
    assert doc["check_reasons"] == ["the publish decision failed; review by hand"]
    assert DB.sweeps.find_one({"id": run_id})["categories"]["outage"]["published"] == 0


# ---------- public routes ----------

def test_public_routes_hide_the_publish_decision():
    tag = f"publishtest{uuid.uuid4().hex[:8]}"
    f = _finding(title=f"Sample Ledger fined {tag}", is_demo=True, status="published", published_at=utcnow(), check_result="review",
                 check_reasons=["sensitive: misconduct (words: fined)"],
                 sensitive={"types": ["misconduct"], "found_by": ["words"], "words": ["fined"]})
    DB.findings.insert_one(f.model_dump())
    try:
        with httpx.Client(base_url=API_URL, timeout=30) as c:
            one = c.get(f"/demo/findings/{f.id}").json()
            listed = [x for x in c.get("/demo/findings", params={"q": tag}).json()["items"] if x["id"] == f.id]
        assert one["id"] == f.id and len(listed) == 1
        for body in [one, *listed]:
            assert not {"sensitive", "check_reasons", "check_result", "status"} & set(body)
    finally:
        DB.findings.delete_many({"id": f.id})
