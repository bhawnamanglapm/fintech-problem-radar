"""Failure alerts, the health check (F11.1) and AI cost with the monthly limit (F11.2). Free: the AI is a pretend
one, and no email is sent (sending is replaced by a pretend sender). The HTTP test needs the backend on 8001."""

import json
import os
import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from dotenv import dotenv_values
from fastapi import BackgroundTasks, HTTPException
from pymongo import MongoClient

import lib.checks as checks
import lib.costs as costs
import lib.monitoring as monitoring
import lib.sweep as sweep
import routers.admin as admin
from email_guard import _assert_safe_email
from lib.monitoring import raise_alert as REAL_RAISE_ALERT
from models.schemas import AIUsage, CATEGORIES, Spend, SweepRun

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")


def _usage(inp=1000, out=100, searches=0, cache=0):
    return SimpleNamespace(input_tokens=inp, output_tokens=out, cache_creation_input_tokens=cache,
                           cache_read_input_tokens=0, server_tool_use=SimpleNamespace(web_search_requests=searches))


@pytest.fixture
def run(monkeypatch):
    """A sweep id and a way to plug in a pretend AI; its findings and the sweep are removed afterwards."""
    tag = f"montest{uuid.uuid4().hex[:8]}"
    run_id = f"sweep-{tag}"
    DB.sweeps.insert_one({"id": run_id, "status": "running", "trigger": "manual",
                          "started_at": datetime.now(timezone.utc)})

    def plug(answer):  # answer(category) -> text, or raises
        async def pretend_ai(prompt: str, session_id: str) -> str:
            return answer(re.search(r"ONE category only: (\w+)", prompt).group(1))
        monkeypatch.setattr(sweep, "_ask_model", pretend_ai)

    yield tag, run_id, plug
    DB.findings.delete_many({"title": {"$regex": f"^{tag}"}})
    DB.sweeps.delete_many({"id": run_id})


WORDS = {"customer_pain": "lantern harbour quartz", "regulation": "meadow copper violin",
         "outage": "glacier pepper saddle", "industry": "orchid tundra walnut"}  # unlike, so nothing is merged


def _item(tag: str, category: str) -> dict:
    return {"title": f"{tag} {category} {WORDS[category]}", "category": category, "severity": 3, "market": "UK",
            "confidence": "reported", "companies": [f"Example {category} Co"], "summary": "s", "impact": "i", "who_affected": "w",
            "buyer": "b", "product_idea": "p", "product_idea_detail": "d", "existing_solutions": [],
            "source_url": f"https://{'www.fca.org.uk' if category == 'regulation' else 'example.com'}/{tag}/{category}",
            "source_name": "Example News", "published_date": "2026-12-20", "key_date": None, "key_date_label": None}


# ---------- F11.1a: alerts after a sweep ----------

@SESSION_LOOP
async def test_a_sweep_that_fails_everywhere_raises_one_failed_alert(run, caught_alerts):
    tag, run_id, plug = run

    def broken(category):
        raise RuntimeError("the AI service is down")
    plug(broken)
    await sweep.execute_sweep(run_id)
    mine = [a for a in caught_alerts if a["key"] == f"sweep:{run_id}"]
    assert len(mine) == 1 and mine[0]["kind"] == "sweep_failed"
    assert any("the AI service is down" in line for line in mine[0]["lines"])


@SESSION_LOOP
async def test_a_failed_category_and_an_empty_sweep_are_reported(run, caught_alerts):
    tag, run_id, plug = run

    def answer(category):
        if category == "outage":
            raise RuntimeError("outage search broke")
        return "[]"
    plug(answer)
    await sweep.execute_sweep(run_id)
    [alert] = [a for a in caught_alerts if a["key"] == f"sweep:{run_id}"]
    assert alert["kind"] == "sweep_problem"
    text = " ".join(alert["lines"])
    assert "Category outage failed: outage search broke" in text and "added no new findings" in text


@SESSION_LOOP
async def test_a_good_sweep_raises_no_alert(run, caught_alerts):
    tag, run_id, plug = run
    plug(lambda category: json.dumps([_item(tag, category)]))
    await sweep.execute_sweep(run_id)
    assert DB.sweeps.find_one({"id": run_id})["added"] == len(CATEGORIES)
    assert not [a for a in caught_alerts if a["key"] == f"sweep:{run_id}"]


@SESSION_LOOP
async def test_email_run_failures_raise_an_alert_and_a_clean_run_does_not(caught_alerts):
    at = datetime(2026, 12, 24, 3, 30, tzinfo=timezone.utc)
    await monitoring.email_run_alert({"day": "2026-12-24", "sent": 5, "failed": 0, "skipped": 1}, at)
    assert caught_alerts == []
    await monitoring.email_run_alert({"day": "2026-12-24", "sent": 5, "failed": 2, "skipped": 0,
                                      "stopped": "Email is not configured yet"}, at)
    [alert] = caught_alerts
    assert alert["kind"] == "email_failed" and alert["key"] == "email:2026-12-24:0330"
    assert any("stopped early: Email is not configured yet" in line for line in alert["lines"])


@SESSION_LOOP
async def test_no_sweep_alert_names_the_last_sweep(caught_alerts):
    await monitoring.no_sweep_alert("2026-12-24", None)
    await monitoring.no_sweep_alert("2026-12-25", datetime(2026, 12, 23, 0, 40, tzinfo=timezone.utc))
    assert [a["key"] for a in caught_alerts] == ["no-sweep:2026-12-24", "no-sweep:2026-12-25"]
    assert "finished never" in caught_alerts[0]["lines"][0] and "2026-12-23 00:40 UTC" in caught_alerts[1]["lines"][0]


# ---------- F11.1a: the real alert, saved once and emailed ----------

@pytest.fixture
def real_alerts(monkeypatch):
    """The real raise_alert with a pretend sender; the alerts it saves are removed afterwards."""
    monkeypatch.setattr(monitoring, "raise_alert", REAL_RAISE_ALERT)
    sent: list[dict] = []
    reply: dict = {"error": None}

    async def pretend_send(**kw):
        if reply["error"]:
            raise reply["error"]
        sent.append(kw)
        return "email-id"
    monkeypatch.setattr(monitoring, "send_email", pretend_send)
    monkeypatch.setenv("ALERT_EMAIL", "editor@example.com, second@example.com")
    monkeypatch.setenv("APP_URL", "https://radar.example.com")
    prefix = f"test-alert-{uuid.uuid4().hex[:8]}"
    yield prefix, sent, reply
    DB.alerts.delete_many({"key": {"$regex": f"^{prefix}"}})


@SESSION_LOOP
async def test_an_alert_is_saved_emailed_once_and_never_repeated(real_alerts):
    prefix, sent, _ = real_alerts
    assert await monitoring.raise_alert(f"{prefix}:a", "sweep_failed", "The sweep failed", ["Error: <boom>"]) is True
    assert await monitoring.raise_alert(f"{prefix}:a", "sweep_failed", "The sweep failed", ["again"]) is False
    assert len(sent) == 1
    mail = sent[0]
    assert mail["to"] == ["editor@example.com", "second@example.com"]
    assert mail["subject"] == "[Fintech Radar] The sweep failed" and mail["idempotency_key"] == f"alert-{prefix}:a"
    assert "&lt;boom&gt;" in mail["html"] and "<boom>" not in mail["html"]
    assert 'href="https://radar.example.com/admin"' in mail["html"]
    _assert_safe_email(mail["subject"], mail["html"])  # passes the app's own email guard
    doc = DB.alerts.find_one({"key": f"{prefix}:a"})
    assert doc["emailed"] is True and doc["email_error"] is None and doc["lines"] == ["Error: <boom>"]


@SESSION_LOOP
async def test_an_alert_that_cannot_be_emailed_is_still_saved_with_the_reason(real_alerts, monkeypatch):
    prefix, sent, reply = real_alerts
    reply["error"] = HTTPException(503, "Email is not configured yet")
    assert await monitoring.raise_alert(f"{prefix}:b", "no_sweep", "No sweep in the last day", ["x"])
    doc = DB.alerts.find_one({"key": f"{prefix}:b"})
    assert doc["emailed"] is False and doc["email_error"] == "Email is not configured yet"

    monkeypatch.setenv("ALERT_EMAIL", "")
    monkeypatch.setenv("ADMIN_EMAIL", "")
    await monitoring.raise_alert(f"{prefix}:c", "no_sweep", "No sweep in the last day", ["x"])
    assert DB.alerts.find_one({"key": f"{prefix}:c"})["email_error"] == "no ALERT_EMAIL or ADMIN_EMAIL is set"
    assert sent == []


def test_alert_recipients_fall_back_to_the_admins(monkeypatch):
    monkeypatch.setenv("ALERT_EMAIL", "")
    monkeypatch.setenv("ADMIN_EMAIL", "Boss@Example.com")
    assert monitoring.recipients() == ["boss@example.com"]


def test_the_alert_email_links_only_to_an_https_site(monkeypatch):
    monkeypatch.setenv("APP_URL", "http://localhost:3000")
    html, text = monitoring.render("Subject", ["one"])
    assert "href" not in html and "localhost" not in text


# ---------- F11.1b: the health check ----------

def test_health_answers_with_the_database_and_sweep_state(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    body = r.json()
    assert body["database"] == "ok" and body["status"] in ("ok", "degraded") and isinstance(body["sweep_overdue"], bool)


@SESSION_LOOP
async def test_health_marks_a_late_sweep_and_a_dead_database(monkeypatch):
    run_id = f"sweep-health-{uuid.uuid4().hex[:8]}"
    finished = datetime.now(timezone.utc)
    DB.sweeps.insert_one({"id": run_id, "status": "completed", "trigger": "schedule", "started_at": finished,
                          "finished_at": finished})
    try:
        assert (await monitoring.health_report(finished + timedelta(hours=1))).sweep_overdue is False
        late = await monitoring.health_report(finished + timedelta(days=30))
        assert late.sweep_overdue is True and late.status == "degraded"
    finally:
        DB.sweeps.delete_one({"id": run_id})

    class DeadDb:
        async def command(self, name):
            raise ConnectionError("no database")
    monkeypatch.setattr(monitoring, "db", DeadDb())
    down = await monitoring.health_report()
    assert down.status == "down" and down.database == "down"


# ---------- F11.2a: usage and cost ----------

def test_call_cost_uses_the_price_table_and_the_search_price():
    assert costs.call_cost("claude-sonnet-5-6", 1_000_000, 0, 0, 0) == (2.0, False)
    assert costs.call_cost("claude-sonnet-5-6", 0, 1_000_000, 0, 3) == (pytest.approx(10.03), False)
    # Haiku 5.5 costs more per token once one prompt is over 100K tokens
    assert costs.call_cost("claude-haiku-5-5", 100_000, 0, 0, 0)[0] == pytest.approx(0.01)
    assert costs.call_cost("claude-haiku-5-5", 200_000, 0, 0, 0)[0] == pytest.approx(0.10)
    # a model not in the table is priced as the dearest one, and marked as an estimate
    dollars, estimated = costs.call_cost("claude-new-model", 1_000_000, 0, 0, 0)
    assert estimated and dollars == max(p[0] for p in costs.PRICES.values())
    assert costs.call_cost("claude-sonnet-5-6", 0, 0, 1000, 0)[1] is True  # cache tokens: an estimate


def test_add_call_sums_tokens_searches_and_cost():
    total = AIUsage(purpose="search", model="claude-sonnet-5-6")
    costs.add_call(total, _usage(1000, 100, searches=2))
    costs.add_call(total, SimpleNamespace(input_tokens=500, output_tokens=50, server_tool_use=None))
    assert (total.calls, total.input_tokens, total.output_tokens, total.searches) == (2, 1500, 150, 2)
    assert total.cost_usd == pytest.approx(1500 * 2 / 1e6 + 150 * 10 / 1e6 + 0.02) and not total.estimated


def test_record_counts_only_inside_collecting():
    costs.record("search", "claude-sonnet-5-6", _usage())  # no sweep: nothing to count into, no error
    with costs.collecting() as used:
        costs.record("search", "claude-sonnet-5-6", _usage(searches=1))
        costs.record("claims", "claude-haiku-5-5", _usage())
        costs.record("claims", "claude-haiku-5-5", None)
    assert {k: v.calls for k, v in used.items()} == {("search", "claude-sonnet-5-6"): 1,
                                                    ("claims", "claude-haiku-5-5"): 1}


@SESSION_LOOP
async def test_a_sweep_saves_usage_and_cost_per_category(run, monkeypatch):
    tag, run_id, plug = run

    async def pretend_ai(prompt: str, session_id: str) -> str:
        costs.record("search", "claude-sonnet-5-6", _usage(1000, 100, searches=2))
        return "[]"
    monkeypatch.setattr(sweep, "_ask_model", pretend_ai)
    await sweep.execute_sweep(run_id)
    doc = DB.sweeps.find_one({"id": run_id}, {"_id": 0})
    SweepRun(**doc)
    each = 1000 * 2 / 1e6 + 100 * 10 / 1e6 + 2 * 0.01
    for c in CATEGORIES:
        [use] = doc["categories"][c]["usage"]
        assert use["purpose"] == "search" and use["calls"] == 1 and use["searches"] == 2
        assert doc["categories"][c]["cost_usd"] == pytest.approx(each)
    assert doc["cost_usd"] == pytest.approx(4 * each) and doc["searches"] == 8 and doc["cost_estimated"] is False


@SESSION_LOOP
async def test_the_claim_check_counts_its_usage(monkeypatch):
    class Reply:
        stop_reason, parsed_output = "end_turn", None
        usage = _usage(2000, 200)

    class Client:
        def __init__(self, api_key):
            self.messages = self

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def parse(self, **kw):
            return Reply()
    monkeypatch.setattr(checks, "AsyncAnthropic", Client)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-not-a-real-key")
    with costs.collecting() as used:
        await checks.check_claims({"title": "t"}, "page text", "https://example.com/a", model="claude-haiku-5-5")
    assert used[("claims", "claude-haiku-5-5")].input_tokens == 2000


# ---------- F11.2b: the monthly limit ----------

@SESSION_LOOP
async def test_month_spend_adds_up_this_months_sweeps(monkeypatch):
    month = datetime(2019, 3, 15, tzinfo=timezone.utc)  # a month no other test uses
    ids = [f"sweep-spend-{uuid.uuid4().hex[:8]}" for _ in range(3)]
    DB.sweeps.insert_many([
        {"id": ids[0], "status": "completed", "started_at": datetime(2019, 3, 1, tzinfo=timezone.utc), "cost_usd": 1.5},
        {"id": ids[1], "status": "failed", "started_at": datetime(2019, 3, 10, tzinfo=timezone.utc), "cost_usd": 2.0,
         "cost_estimated": True},
        {"id": ids[2], "status": "completed", "started_at": datetime(2019, 2, 28, tzinfo=timezone.utc), "cost_usd": 9.0},
    ])
    try:
        monkeypatch.setenv("MONTHLY_AI_LIMIT_USD", "5")
        spend = await costs.month_spend(month)
        assert (spend.month, spend.spent_usd, spend.sweeps, spend.estimated, spend.reached) == ("2019-03", 3.5, 2, True, False)
        monkeypatch.setenv("MONTHLY_AI_LIMIT_USD", "3.5")
        assert (await costs.month_spend(month)).reached is True
    finally:
        DB.sweeps.delete_many({"id": {"$in": ids}})


def test_the_monthly_limit_setting(monkeypatch):
    monkeypatch.delenv("MONTHLY_AI_LIMIT_USD", raising=False)
    assert costs.monthly_limit() == costs.DEFAULT_MONTHLY_LIMIT
    for bad in ("lots", "-1"):
        monkeypatch.setenv("MONTHLY_AI_LIMIT_USD", bad)
        assert costs.monthly_limit() == costs.DEFAULT_MONTHLY_LIMIT
    monkeypatch.setenv("MONTHLY_AI_LIMIT_USD", "0")  # 0 stops every sweep
    assert costs.monthly_limit() == 0


REACHED = Spend(month="2026-12", spent_usd=31.0, limit_usd=30.0, sweeps=20, estimated=False, reached=True)


@SESSION_LOOP
async def test_a_manual_sweep_is_refused_at_the_limit_and_the_editors_are_told(monkeypatch, caught_alerts):
    async def none():
        return None

    async def reached():
        return REACHED
    started = []

    async def start(trigger):
        started.append(trigger)
    monkeypatch.setattr(admin, "running_sweep", none)
    monkeypatch.setattr(admin, "month_spend", reached)
    monkeypatch.setattr(admin, "start_sweep", start)
    with pytest.raises(HTTPException) as e:
        await admin.run_sweep(BackgroundTasks(), admin={"role": "admin"})
    assert e.value.status_code == 409 and "$31.00 of $30.00" in e.value.detail and started == []
    assert [a["key"] for a in caught_alerts] == ["limit:2026-12"]


@SESSION_LOOP
async def test_the_scheduled_sweep_is_skipped_at_the_limit(monkeypatch, caught_alerts):
    async def key(request, kind):
        return "run-1"

    async def none():
        return None

    async def reached():
        return REACHED
    monkeypatch.setattr(admin, "_cron_run_key", key)
    monkeypatch.setattr(admin, "running_sweep", none)
    monkeypatch.setattr(admin, "month_spend", reached)
    tasks = BackgroundTasks()
    out = await admin.cron_sweep(None, tasks)
    assert out == {"accepted": True, "skipped": "monthly AI limit reached"} and tasks.tasks == []
    assert caught_alerts[0]["kind"] == "limit_reached"
