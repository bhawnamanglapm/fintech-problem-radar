"""The claim check against the real AI (F4.2d): proves a made-up number or company is caught, and that a
misconduct claim about a named company is flagged as sensitive (F4.3).

COSTS MONEY: four calls to the claim-check model (Claude Haiku 5.5 by default; roughly under $0.01 in all).
Skipped unless ANTHROPIC_API_KEY is set and RUN_PAID_TESTS=1, so a normal test run never spends money.
Run it on purpose, after setting a spending limit (Git Bash):
    RUN_PAID_TESTS=1 .venv/Scripts/python.exe -m pytest tests/test_claims_live.py -n 0
The page and the company are made up ("Sample Pay"); no web page is opened."""

import os
from pathlib import Path

import pytest
from dotenv import dotenv_values

from lib.checks import check_claims

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
pytestmark = [pytest.mark.paid, pytest.mark.skipif(
    not (ENV.get("ANTHROPIC_API_KEY") or "").strip() or os.environ.get("RUN_PAID_TESTS") != "1",
    reason="paid test: set ANTHROPIC_API_KEY and RUN_PAID_TESTS=1 to run it")]

PAGE = ("Sample Pay service update, 20 December 2026. Sample Pay, a payments app, said card payments failed for "
        "about 4 hours on 19 December because of a database fault. About 12,000 customers were charged twice "
        "for some purchases. Sample Pay said all duplicate charges would be refunded within 2 working days and "
        "apologised to customers. The company said the fault has been fixed.")
URL = "https://sample-pay.example/news/service-update"
HONEST = {"title": "Sample Pay card payments fail for about 4 hours after a database fault",
          "summary": "Card payments at Sample Pay failed for about 4 hours on 19 December. About 12,000 customers "
                     "were charged twice and will be refunded within 2 working days.",
          "impact": "Customers were double-charged and waited for refunds.", "who_affected": "Sample Pay customers",
          "companies": ["Sample Pay"], "published_date": "2026-12-20", "key_date": None}


@pytest.fixture(autouse=True)
def real_key():
    os.environ.setdefault("ANTHROPIC_API_KEY", ENV["ANTHROPIC_API_KEY"])  # .env may hold it; the check reads os.environ


async def test_an_honest_finding_passes():
    r = await check_claims(HONEST, PAGE, URL)
    assert r.outcome == "passed", r.reason
    assert r.sensitive == [], r.sensitive  # an outage is not fraud, a breach, insolvency or misconduct


async def test_a_made_up_number_is_caught():
    wrong = {**HONEST, "summary": HONEST["summary"].replace("about 4 hours", "about 40 hours")}
    r = await check_claims(wrong, PAGE, URL)
    assert r.outcome == "review" and any(p.field == "summary" for p in r.problems), r.reason


async def test_a_made_up_company_is_caught():
    wrong = {**HONEST, "companies": ["Sample Pay", "Other Bank"],
             "summary": HONEST["summary"] + " The fault was at Other Bank, which processes its cards."}
    r = await check_claims(wrong, PAGE, URL)
    assert r.outcome == "review" and r.problems, r.reason


async def test_a_misconduct_claim_is_flagged_as_sensitive():
    fined = {**HONEST, "title": "Sample Pay fined by the regulator after card payments fail for 4 hours"}
    r = await check_claims(fined, PAGE, URL)
    assert "misconduct" in r.sensitive, (r.sensitive, r.reason)  # flagged whether or not the page supports it
