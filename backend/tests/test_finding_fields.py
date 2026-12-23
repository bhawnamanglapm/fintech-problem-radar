"""Every field on the Finding fields tab (plan/finding-fields.md): checked, saved, reloaded, and shown in the
public API without the editor's fields."""

import os
import uuid
from datetime import timezone
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from pydantic import ValidationError
from pymongo import MongoClient

from lib.sweep import _clean_item
from models.schemas import Finding, FindingPublic, utcnow
from tests.conftest import API_URL

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]

INTERNAL = {"status", "check_result", "published_at", "reviewed_by", "review_reason"}


def _complete(**over) -> dict:
    """A finding with every field on the tab filled in."""
    base = dict(
        title="RBI tightens rules on payment aggregator escrow accounts", category="regulation", severity=4,
        region="India", market="India", companies=["Example Payments"],
        summary="The regulator issued new escrow rules for payment aggregators.",
        impact="Aggregators must change settlement flows before the deadline.",
        who_affected="Payment aggregators and the merchants they serve.",
        product_idea="Escrow compliance checker", product_idea_detail="Checks settlement flows against the rules.",
        source_url="https://example.com/rbi-circular", source_name="Example Regulator",
        extra_sources=[{"name": "Example News", "url": "https://example.com/news"}],
        published_date="2026-12-20", confidence="official", key_date="2027-03-31", key_date_label="takes_effect",
        buyer="Compliance heads at payment aggregators",
        existing_solutions=[{"name": "Example RegTech", "url": "https://example.com/regtech"}],
        correction_note="Deadline corrected on 2026-12-22.",
        status="published", check_result="All checks passed.", published_at=utcnow(),
        reviewed_by="editor@example.com", review_reason=None, sweep_id="sweep-test", is_demo=True)
    return {**base, **over}


# ---------- checks ----------

def test_a_complete_finding_is_valid():
    f = Finding(**_complete())
    assert f.market == "India" and f.confidence == "official" and f.existing_solutions[0].name == "Example RegTech"


def test_new_fields_are_optional_until_the_publish_checks():
    f = Finding(title="t", category="outage", severity=2, region="India", summary="s", product_idea="p",
                source_url="https://example.com")
    assert f.status == "pending" and f.market is None and f.existing_solutions == []


@pytest.mark.parametrize("field, value", [
    ("market", "Asia"), ("confidence", "rumour"), ("key_date_label", "deadline"), ("status", "draft"),
    ("published_date", "Dec 2026"), ("published_date", "2026-02-30"), ("key_date", "31/03/2027"),
    ("existing_solutions", [{"name": "x", "url": "ftp://example.com"}]),
])
def test_wrong_values_are_refused(field, value):
    with pytest.raises(ValidationError):
        Finding(**_complete(**{field: value}))


def test_key_date_and_its_label_go_together():
    with pytest.raises(ValidationError):
        Finding(**_complete(key_date=None))          # label without a date
    with pytest.raises(ValidationError):
        Finding(**_complete(key_date_label=None))    # date without a label
    assert Finding(**_complete(key_date=None, key_date_label=None)).key_date is None


def test_status_rules():
    with pytest.raises(ValidationError):
        Finding(**_complete(published_at=None))                      # published needs published_at
    for status in ("rejected", "withdrawn"):
        with pytest.raises(ValidationError):
            Finding(**_complete(status=status, review_reason="  "))  # needs a reason
        assert Finding(**_complete(status=status, review_reason="Source was removed")).status == status


def test_public_shape_has_no_editor_fields():
    assert INTERNAL.isdisjoint(FindingPublic.model_fields)
    assert INTERNAL <= set(Finding.model_fields)


# ---------- the sweep's tidy-up of AI answers ----------

def test_sweep_keeps_an_item_with_a_bad_date_and_drops_review_fields():
    raw = _complete(published_date="Dec 2026", status="published", reviewed_by="someone", id="chosen-id",
                    is_demo=True, correction_note="x")
    item = _clean_item(raw)
    assert item["published_date"] is None
    assert not ({"status", "published_at", "reviewed_by", "review_reason", "check_result", "id", "is_demo",
                 "correction_note"} & set(item))
    f = Finding(**item, sweep_id="s", is_demo=False)
    assert f.status == "pending" and f.id != "chosen-id"


# ---------- saved, reloaded and shown ----------

@pytest.fixture
def stored():
    f = Finding(**_complete(title=f"fieldtest{uuid.uuid4().hex[:8]} escrow rules"))
    DB.findings.insert_one(f.model_dump())
    yield f
    DB.findings.delete_many({"id": f.id})


def _aware(v):
    return v.replace(tzinfo=timezone.utc) if hasattr(v, "tzinfo") and v.tzinfo is None else v


def test_saves_and_reloads_unchanged(stored):
    doc = DB.findings.find_one({"id": stored.id}, {"_id": 0})
    reloaded = Finding(**{k: _aware(v) for k, v in doc.items()})
    want, got = stored.model_dump(), reloaded.model_dump()
    for key in ("found_at", "published_at"):  # Mongo keeps milliseconds only
        assert abs((want.pop(key) - got.pop(key)).total_seconds()) < 0.001
    assert got == want


def test_api_shows_every_public_field_and_no_editor_field(stored):
    with httpx.Client(base_url=API_URL, timeout=30) as c:
        body = c.get(f"/demo/findings/{stored.id}").json()
        assert set(body) == set(FindingPublic.model_fields)
        assert body["market"] == "India" and body["key_date"] == "2027-03-31"
        assert body["existing_solutions"] == [{"name": "Example RegTech", "url": "https://example.com/regtech"}]
        assert body["extra_sources"][0]["name"] == "Example News"
        listed = c.get("/demo/findings", params={"q": stored.title.split()[0]}).json()["items"]
        assert [i["id"] for i in listed] == [stored.id]
        assert INTERNAL.isdisjoint(listed[0])


def test_new_indexes_exist():
    names = set(DB.findings.index_information())
    assert {"status_published", "market_found"} <= names
