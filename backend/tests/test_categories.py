"""The four fintech categories: what is accepted, how findings filter, and the daily trend counts."""

import hashlib
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from pydantic import ValidationError
from pymongo import MongoClient

from models.schemas import CATEGORIES, Finding, Prefs, utcnow
from routers.findings import daily_counts
from tests.conftest import API_URL

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]

FINTECH = ["customer_pain", "regulation", "outage", "industry"]
TRAVEL = ["traveler_pain", "gov_policy", "website_app"]


def _finding(**over) -> dict:
    base = dict(title="UPI payments fail for an hour", category="outage", severity=3, region="India",
                companies=["NPCI"], summary="s", impact="i", who_affected="w", product_idea="p",
                product_idea_detail="d", source_url="https://example.com/a", source_name="Example")
    return {**base, **over}


# ---------- the category list ----------

def test_categories_are_the_fintech_four():
    assert CATEGORIES == FINTECH


@pytest.mark.parametrize("category", FINTECH)
def test_finding_accepts_each_fintech_category(category):
    assert Finding(**_finding(category=category)).category == category


@pytest.mark.parametrize("category", TRAVEL)
def test_finding_rejects_travel_categories(category):
    with pytest.raises(ValidationError):
        Finding(**_finding(category=category))


def test_prefs_default_to_every_category_and_reject_travel_ones():
    assert Prefs().categories == FINTECH
    with pytest.raises(ValidationError):
        Prefs(categories=["customer_pain", "traveler_pain"])


def test_sample_findings_use_fintech_categories():
    from seed import build_samples  # builds each sample as a Finding, so values are validated
    assert {f.category for f in build_samples(datetime.now(timezone.utc))} == set(FINTECH)


# ---------- daily trend counts ----------

def test_daily_counts_have_every_category_per_day():
    days = ["2026-12-20", "2026-12-21"]
    at = lambda day: datetime.fromisoformat(f"{day}T10:00:00+00:00")  # noqa: E731
    docs = [{"category": "outage", "found_at": at("2026-12-20")},
            {"category": "outage", "found_at": at("2026-12-20")},
            {"category": "regulation", "found_at": at("2026-12-21")},
            {"category": "traveler_pain", "found_at": at("2026-12-21")},  # old category: total only
            {"category": "industry", "found_at": at("2026-11-01")}]       # outside the window
    points = daily_counts(docs, days)
    assert [p.date for p in points] == days
    for p in points:
        assert list(p.by_category) == FINTECH
    assert points[0].by_category == {"customer_pain": 0, "regulation": 0, "outage": 2, "industry": 0}
    assert points[0].total == 2
    assert points[1].by_category["regulation"] == 1 and points[1].total == 2


# ---------- against the running server ----------

@pytest.fixture
def tagged_demo_findings():
    tag = f"cattest{uuid.uuid4().hex[:8]}"
    docs = [Finding(**_finding(title=f"{tag} regulator fines a lender", category="regulation"), is_demo=True,
                    status="published", published_at=utcnow()),
            Finding(**_finding(title=f"{tag} card payments down", category="outage"), is_demo=True,
                    status="published", published_at=utcnow())]
    DB.findings.insert_many([d.model_dump() for d in docs])
    yield tag
    DB.findings.delete_many({"title": {"$regex": f"^{tag} "}})


def test_category_filter_returns_only_that_category(tagged_demo_findings):
    with httpx.Client(base_url=API_URL, timeout=30) as c:
        body = c.get("/demo/findings", params={"q": tagged_demo_findings, "category": "regulation"}).json()
        assert [i["category"] for i in body["items"]] == ["regulation"]
        both = c.get("/demo/findings", params={"q": tagged_demo_findings}).json()
        assert sorted(i["category"] for i in both["items"]) == ["outage", "regulation"]


@pytest.fixture
def signed_in():
    email = f"cat-test-{uuid.uuid4().hex[:10]}@example.com"
    token = secrets.token_urlsafe(32)
    DB.login_tokens.insert_one({"token_hash": hashlib.sha256(token.encode()).hexdigest(), "email": email,
                                "expires_at": datetime.now(timezone.utc) + timedelta(minutes=15)})
    with httpx.Client(base_url=API_URL, timeout=30) as c:
        assert c.post("/auth/verify", json={"token": token}).status_code == 200
        yield c
    user = DB.users.find_one({"email": email})
    if user:
        DB.sessions.delete_many({"user_id": user["user_id"]})
        DB.users.delete_one({"_id": user["_id"]})
    DB.login_tokens.delete_many({"email": email})


def test_prefs_with_a_travel_category_are_refused(signed_in):
    prefs = {"digest_per_day": 1, "categories": FINTECH, "email_on": True}
    assert signed_in.put("/me/prefs", json={**prefs, "categories": ["traveler_pain"]}).status_code == 422
    ok = signed_in.put("/me/prefs", json=prefs)
    assert ok.status_code == 200, ok.text
    assert ok.json()["prefs"]["categories"] == FINTECH
