"""F6.3d: each finding page has its own title and share preview, written by the server because link previews
never run the app's JavaScript. Free: no AI call. The HTTP test needs the backend on 8001 and a built site."""
import os
import uuid
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

from lib import share
from models.schemas import Finding, utcnow
from tests.conftest import API_URL

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
SITE = API_URL.rsplit("/api", 1)[0]
BASE = """<!doctype html><html><head>
    <title>Fintech Problem Radar — fintech problems, found daily</title>
    <meta name="description" content="Site-wide text." />
    <meta property="og:title" content="Fintech Problem Radar" />
    <meta name="twitter:card" content="summary" />
  </head><body><div id="root"></div></body></html>"""


@pytest.mark.parametrize("path, expected", [
    ("finding/abc-123", (False, "abc-123")), ("demo/finding/abc-123", (True, "abc-123")),
    ("finding/abc-123/", (False, "abc-123")), ("live", None), ("finding/", None), ("finding/a/b", None),
    ("finding/<script>", None), ("assets/finding/x", None),
])
def test_finding_paths(path, expected):
    assert share.finding_path(path) == expected


def test_a_finding_page_gets_its_own_title_and_preview():
    page = share.finding_page(BASE, {"title": "Ledger transfers stuck", "summary": "Transfers were stuck for two days."},
                              "https://radar.example/finding/1")
    assert "<title>Ledger transfers stuck — Fintech Problem Radar</title>" in page
    assert '<meta name="description" content="Transfers were stuck for two days." />' in page
    assert '<meta property="og:title" content="Ledger transfers stuck" />' in page
    assert '<meta property="og:url" content="https://radar.example/finding/1" />' in page
    assert '<meta property="og:type" content="article" />' in page
    assert "Site-wide text" not in page and page.count('property="og:title"') == 1 and page.count("twitter:card") == 1


def test_preview_text_is_escaped_and_shortened():
    page = share.finding_page(BASE, {"title": 'Fees "doubled" <b>overnight</b>', "summary": "word " * 100}, "")
    assert "<b>" not in page and "&quot;doubled&quot;" in page and "og:url" not in page
    description = page.split('<meta name="description" content="', 1)[1].split('"', 1)[0]
    assert len(description) <= share.DESCRIPTION_MAX and description.endswith("…")


def test_samples_say_so_and_the_gate_hides_the_summary():
    sample = share.finding_page(BASE, {"title": "T", "summary": "S", "is_demo": True}, "")
    assert 'content="Sample finding (example data). S"' in sample
    gated = share.finding_page(BASE, {"title": "T", "summary": "Secret detail"}, "", show_summary=False)
    assert "Secret detail" not in gated and 'og:title" content="T"' in gated


@pytest.fixture
def published():
    tag = f"sharetest{uuid.uuid4().hex[:8]}"
    f = Finding(title=f"{tag} Sample Bank card outage", category="outage", severity=3, market="UK", region="UK",
                summary="Cards failed at tills for a morning.", impact="i", who_affected="w", product_idea="p",
                source_url=f"https://bank.example/{tag}", status="published", published_at=utcnow())
    hidden = Finding(title=f"{tag} Sample Bank hidden", category="outage", severity=3, market="UK", region="UK",
                     summary="Not public.", impact="i", who_affected="w", product_idea="p",
                     source_url=f"https://bank.example/{tag}/hidden")
    DB.findings.insert_many([f.model_dump(), hidden.model_dump()])
    yield f, hidden
    DB.findings.delete_many({"id": {"$in": [f.id, hidden.id]}})


def test_the_server_writes_the_preview_into_finding_pages(published):
    f, hidden = published
    if not (Path(__file__).parents[2] / "frontend" / "dist" / "index.html").is_file():
        pytest.skip("the site is not built")
    with httpx.Client(base_url=SITE, timeout=30) as c:
        page = c.get(f"/finding/{f.id}")
        assert page.status_code == 200 and f"<title>{f.title} — Fintech Problem Radar</title>" in page.text
        assert 'id="root"' in page.text  # still the app
        plain = c.get(f"/finding/{hidden.id}").text  # pending: no preview, never its text
        assert "Not public" not in plain and hidden.title not in plain
        assert f.title not in c.get(f"/demo/finding/{f.id}").text  # a live finding is not a sample
