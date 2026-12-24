"""Findings researched outside the app (research.py): the queue route's secret, the sweep's rules, no repeats, and
nothing published without an editor. Free: the source page check is replaced, so no page is opened."""

import copy
import uuid

import httpx
import pytest

import research
import starter
from lib.checks import SourceResult
from lib.db import db
from tests.conftest import API_URL

SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")


def _item(**over) -> dict:
    tag = uuid.uuid4().hex[:10]
    return {**copy.deepcopy(starter.load_items()[0]), "title": f"Zebra{tag} wallet {tag} stops {tag}",
            "summary": f"Quokka{tag} {tag}.", "companies": [f"Test{tag}"], "source_url": f"https://example.org/{tag}", **over}


def test_the_route_needs_the_schedule_secret():
    with httpx.Client(base_url=API_URL, timeout=30) as c:
        assert c.post("/cron/findings", json={"items": [_item()]}).status_code == 401


def test_the_file_check_finds_bad_items(tmp_path, capsys):
    import json
    good, bad = tmp_path / "good.json", tmp_path / "bad.json"
    good.write_text(json.dumps([_item()]), encoding="utf-8")
    bad.write_text(json.dumps([_item(market="Mars"), _item(source_url="https://www.rbi.org.in/x"),
                               _item(category="regulation"), "text"]), encoding="utf-8")
    assert research.main(str(good)) == 0
    assert research.main(str(bad)) == 1 and "4 to fix" in capsys.readouterr().out


@SESSION_LOOP
async def test_a_batch_waits_for_review_and_is_never_added_twice(monkeypatch):
    async def page_passes(*_, **__):
        return SourceResult("passed", "ok")

    monkeypatch.setattr(research, "_check", page_passes)
    batch = f"research-test-{uuid.uuid4().hex[:8]}"
    first, second = _item(), _item()
    try:
        assert await research.queue_findings([first, second, copy.deepcopy(first), {"title": "x"}], batch) == 2
        docs = await db.findings.find({"sweep_id": batch}).to_list(10)
        assert {d["status"] for d in docs} == {"pending"} and all(d["check_reasons"] for d in docs)
        assert await research.queue_findings([first, second], batch) == 0
    finally:
        await db.findings.delete_many({"sweep_id": batch})
