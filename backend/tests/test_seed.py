"""The sample demo findings (seed.py): fintech only, every category and launch market, placeholder brands.
Checks the list itself; no database or server needed."""

import re
from collections import Counter
from datetime import date, timedelta
from typing import get_args

from models.schemas import CATEGORIES, Market, utcnow
from seed import DEMO, build_samples

NOW = utcnow()
SAMPLES = build_samples(NOW)
# Real firms and regulators in the launch markets; the samples must name none of them.
REAL_BRANDS = ["PhonePe", "Paytm", "Google Pay", "HDFC", "ICICI", "SBI", "NPCI", "RBI", "SEBI", "Revolut",
               "Monzo", "Starling", "Chime", "Stripe", "PayPal", "Klarna", "Affirm", "Mastercard", "CFPB", "FCA",
               "MAS", "Grab", "DBS", "ECB", "EBA"]
TEXT_FIELDS = ("title", "summary", "impact", "who_affected", "buyer", "product_idea", "product_idea_detail")


def test_twelve_samples_three_per_category():
    assert len(SAMPLES) == 12
    assert Counter(f.category for f in SAMPLES) == {c: 3 for c in CATEGORIES}


def test_every_launch_market_is_used():
    assert {f.market for f in SAMPLES} == set(get_args(Market))


def test_samples_are_marked_demo_and_carry_the_new_fields():
    for f in SAMPLES:
        assert f.is_demo is True
        assert f.market and f.confidence and f.buyer, f.title
        assert f.source_url == "https://example.com/demo/"
        assert f.existing_solutions == [] and f.extra_sources == []
        assert f.status == "published" and f.published_at == f.found_at  # shown on the demo board (F5.1)


def test_regulation_samples_have_a_future_key_date():
    for f in SAMPLES:
        if f.category == "regulation":
            assert f.key_date_label in ("takes_effect", "comments_close"), f.title
            assert date.fromisoformat(f.key_date) > NOW.date(), f.title
        else:
            assert f.key_date is None and f.key_date_label is None, f.title


def test_key_date_moves_with_the_seed_day():
    later = build_samples(NOW + timedelta(days=100))
    for a, b in zip(SAMPLES, later):
        if a.key_date:
            assert date.fromisoformat(b.key_date) - date.fromisoformat(a.key_date) == timedelta(days=100)


def test_no_travel_stories_left():
    travel = re.compile(r"\b(airline|airport|flight|hotel|visa|boarding|passenger|cruise|tourist)s?\b", re.I)
    for f in SAMPLES:
        for field in TEXT_FIELDS:
            assert not travel.search(getattr(f, field)), f"{f.title}: {field}"


def test_companies_are_placeholders_not_real_brands():
    examples = REAL_BRANDS
    for f in SAMPLES:
        assert f.companies, f.title
        for c in f.companies:
            assert c.startswith("Sample "), f"{f.title}: {c}"
        text = " ".join(getattr(f, k) for k in TEXT_FIELDS)
        for brand in examples:
            assert brand not in text, f"{f.title} names {brand}"


def test_seed_list_is_not_changed_by_building():
    build_samples(NOW)
    assert sum("key_in_days" in d for d in DEMO) == 3


async def test_an_empty_live_demo_board_is_seeded_once(monkeypatch):
    """At startup the live server loads the samples only when the demo board has none."""
    import seed

    runs = []

    class Findings:
        found = None

        async def find_one(self, *_):
            return self.found

    class Db:
        findings = Findings()

    async def fake_main():
        runs.append(1)
        Findings.found = {"_id": 1}

    monkeypatch.setattr(seed, "db", Db())
    monkeypatch.setattr(seed, "main", fake_main)
    await seed.seed_if_empty()
    await seed.seed_if_empty()
    assert runs == [1]
