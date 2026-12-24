"""F7.1: the board filters by one or more markets and categories together; region is gone.
Free: no AI call. The HTTP tests need the backend on 8001 and use demo findings, which anyone can browse."""
import os
import uuid
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from pydantic import ValidationError
from pymongo import MongoClient

from models.schemas import CATEGORIES, CHOOSABLE_MARKETS, Finding, ViewFilters, split_choices, utcnow
from routers.findings import build_query
from tests.conftest import API_URL

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]

# (category, market) of each test finding
SHELF = [("outage", "India"), ("regulation", "India"), ("outage", "UK"), ("industry", "US"),
         ("regulation", "Global"), ("customer_pain", "Singapore")]


# ---------- reading the lists ----------

def test_split_choices_keeps_the_allowed_order_without_repeats():
    assert split_choices(" outage, regulation,outage ", CATEGORIES, "category") == ["regulation", "outage"]
    assert split_choices("", CATEGORIES, "category") == []
    assert split_choices(",", CATEGORIES, "category") == []


def test_split_choices_names_an_unknown_value():
    with pytest.raises(ValueError, match="unknown market: Mars"):
        split_choices("India,Mars", CHOOSABLE_MARKETS, "market")


def test_a_market_choice_includes_global_findings():
    q = build_query(True, "", ["outage"], 0, ["UK", "India"], "")
    assert q["category"] == {"$in": ["outage"]}
    assert q["market"] == {"$in": ["Global", "India", "UK"]}
    assert "market" not in build_query(True, "", [], 0, [], "") and "region" not in build_query(True, "", [], 0, [], "")


def test_saved_view_filters_are_tidied_and_old_region_is_dropped():
    v = ViewFilters(category="outage,regulation", market="UK,India", region="India")
    assert (v.category, v.market) == ("regulation,outage", "India,UK")
    assert "region" not in v.model_dump()
    with pytest.raises(ValidationError):
        ViewFilters(market="Asia")
    with pytest.raises(ValidationError):
        ViewFilters(category="fraud")


# ---------- over HTTP ----------

@pytest.fixture(scope="module")
def shelf():
    tag = f"markettest{uuid.uuid4().hex[:8]}"
    now = utcnow()
    docs = [Finding(title=f"{tag} {cat} in {market}", category=cat, severity=3, market=market,
                    companies=[f"Sample {tag}"], summary="s", impact="i", who_affected="w", product_idea="p",
                    source_url=f"https://market.example/{tag}/{i}", is_demo=True, status="published",
                    found_at=now, published_at=now).model_dump()
            for i, (cat, market) in enumerate(SHELF)]
    DB.findings.insert_many(docs)
    with httpx.Client(base_url=API_URL, timeout=30) as c:
        yield {"tag": tag, "client": c}
    DB.findings.delete_many({"title": {"$regex": f"^{tag} "}})


def _titles(shelf, **params) -> set[str]:
    r = shelf["client"].get("/demo/findings", params={"q": shelf["tag"], **params})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total"] == len(body["items"])
    return {f["title"].removeprefix(shelf["tag"] + " ") for f in body["items"]}


def test_no_filter_shows_every_market(shelf):
    assert len(_titles(shelf)) == len(SHELF)


def test_several_categories(shelf):
    assert _titles(shelf, category="outage,regulation") == {
        "outage in India", "regulation in India", "outage in UK", "regulation in Global"}


def test_one_market_also_shows_global_findings(shelf):
    assert _titles(shelf, market="India") == {"outage in India", "regulation in India", "regulation in Global"}


def test_several_markets(shelf):
    assert _titles(shelf, market="UK,US") == {"outage in UK", "industry in US", "regulation in Global"}


def test_market_and_category_work_together(shelf):
    assert _titles(shelf, market="India,UK", category="outage") == {"outage in India", "outage in UK"}
    assert _titles(shelf, market="Singapore", category="industry") == set()


@pytest.mark.parametrize("params", [{"market": "Asia"}, {"category": "fraud"}, {"market": "India,india"}])
def test_an_unknown_choice_is_refused(shelf, params):
    r = shelf["client"].get("/demo/findings", params={"q": shelf["tag"], **params})
    assert r.status_code == 422 and "Unknown" in r.json()["detail"]


def test_region_is_gone_from_findings_facets_and_trends(shelf):
    c = shelf["client"]
    item = c.get("/demo/findings", params={"q": shelf["tag"]}).json()["items"][0]
    assert "region" not in item and item["market"]
    assert c.get("/facets", params={"demo": "true"}).json().keys() == {"brands"}
    trends = c.get("/trends").json()
    assert "regions" not in trends and "markets" in trends
