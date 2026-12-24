"""The researched starter findings (starter.py): they keep the sweep's rules and never publish by themselves."""

import starter
from lib.checks import SourceResult
from lib.sweep import _clean_item, _source_problem
from models.schemas import Finding


def test_every_item_keeps_the_sweep_rules():
    items = starter.load_items()
    assert len({i["source_url"] for i in items}) == len(items) >= 10
    for raw in items:
        f = Finding(**_clean_item(raw), is_demo=False)
        assert _source_problem(f) is None, f.title
        assert len(f.title) <= 110 and f.market and f.confidence and f.buyer and f.source_name, f.title


class _Findings:
    def __init__(self):
        self.docs = []

    async def find_one(self, query, *_):
        if "url_key" in query:
            return next((d for d in self.docs if d["url_key"] == query["url_key"]), None)
        return next((d for d in self.docs if d["sweep_id"] != query["sweep_id"]["$ne"]), None)

    async def insert_one(self, doc):
        self.docs.append(doc)


async def test_they_wait_for_an_editor_and_load_once(monkeypatch):
    class Db:
        findings = _Findings()

    async def page_passes(*_, **__):
        return SourceResult("passed", "ok")

    monkeypatch.setattr(starter, "db", Db)
    monkeypatch.setattr(starter, "_check", page_passes)
    total = len(starter.load_items())
    assert await starter.add_starter_findings() == total
    assert {d["status"] for d in Db.findings.docs} == {"pending"}
    assert all(d["published_at"] is None and d["check_reasons"] for d in Db.findings.docs)
    assert await starter.add_starter_findings() == 0
    del Db.findings.docs[4:]  # a restart part-way through
    assert await starter.add_starter_findings() == total - 4
    Db.findings.docs[:] = [{"sweep_id": "a-real-sweep", "url_key": "x"}]
    assert await starter.add_starter_findings() == 0  # a sweep has filled the board
