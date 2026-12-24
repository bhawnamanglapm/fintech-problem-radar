"""F8.2: one sweep and one email a day, with review time between them; nobody gets two emails a day, even if
the email run repeats. Free: send_email is replaced, and the cron routes get a made-up test secret."""
import json
import os
import uuid
from datetime import timedelta
from pathlib import Path

import pytest
from dotenv import dotenv_values
from fastapi import BackgroundTasks, HTTPException
from pymongo import MongoClient
from starlette.requests import Request

from lib import digest
from lib.consent import entry
from models.schemas import Finding, utcnow
from routers import admin

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")
BASE = "https://radar.example.com"
DAY = "2026-12-24"
WORKFLOWS = Path(__file__).parent.parent.parent / ".github" / "workflows"


# ---------- the schedule (F8.2a, F8.2c) ----------

def test_one_sweep_a_day_and_the_email_three_hours_later():
    sweep = (WORKFLOWS / "scheduled-sweep.yml").read_text()
    email = (WORKFLOWS / "daily-email.yml").read_text()
    assert 'cron: "30 0 * * *"' in sweep and sweep.count("cron:") == 1
    assert 'cron: "30 3 * * *"' in email and 'cron: "30 5 * * *"' in email
    assert "/api/cron/digest" in email and "/api/cron/digest" not in sweep


# ---------- a run, with its own people ----------

@pytest.fixture
def people(monkeypatch):
    """Three subscribers in an environment of their own, so other tests' accounts are never emailed."""
    env = f"dailyrun-{uuid.uuid4().hex[:8]}"
    monkeypatch.setattr(digest, "IN_ENV", {"env": env})
    users = [{"user_id": f"{env}-{i}", "email": f"{env}-{i}@example.com", "env": env, "role": "member",
              "unsub_token": f"t{i}", "prefs": {"email_on": i != 2, "categories": ["industry"], "markets": ["EU"]},
              "email_consent": entry(True, "account page")}
             for i in range(3)]  # the third has email off
    DB.users.insert_many([dict(u) for u in users])
    sent = []

    async def fake_send(**kw):
        sent.append(kw)
        return f"email-{len(sent)}"
    monkeypatch.setattr(digest, "send_email", fake_send)
    yield {"env": env, "users": users, "sent": sent}
    ids = [u["user_id"] for u in users]
    DB.users.delete_many({"env": env})
    DB.digest_sends.delete_many({"user_id": {"$in": ids}})
    DB.sent_findings.delete_many({"user_id": {"$in": ids}})
    DB.digest_runs.delete_many({"day": DAY})  # only this file writes runs for this made-up day


def _sweeps(monkeypatch, running=False, finished_ago=timedelta(hours=3)):
    async def state():
        return running, (utcnow() - finished_ago) if finished_ago is not None else None
    monkeypatch.setattr(digest, "sweep_state", state)


async def _run(people) -> dict:
    return await digest.send_daily_emails(BASE, DAY)


@SESSION_LOOP
async def test_running_twice_sends_one_email_each(people, monkeypatch):
    _sweeps(monkeypatch)
    first = await _run(people)
    assert (first["sent"], first["already"]) == (2, 0)  # the one with email off gets nothing
    second = await _run(people)
    assert (second["sent"], second["already"]) == (0, 2)
    assert len(people["sent"]) == 2
    assert {s["idempotency_key"] for s in people["sent"]} == {f"daily-{u['user_id']}-{DAY}" for u in people["users"][:2]}
    rows = list(DB.digest_sends.find({"user_id": {"$in": [u["user_id"] for u in people["users"]]}}, {"_id": 0}))
    assert sorted(r["status"] for r in rows) == ["sent", "sent"] and all(r["email_id"] for r in rows)


@SESSION_LOOP
async def test_it_waits_while_a_sweep_runs_or_has_just_finished(people, monkeypatch):
    _sweeps(monkeypatch, running=True)
    assert "waiting" in await digest.send_daily_emails(BASE, DAY)
    _sweeps(monkeypatch, finished_ago=timedelta(minutes=20))
    assert "review time" in (await digest.send_daily_emails(BASE, DAY))["waiting"]
    assert people["sent"] == []


@SESSION_LOOP
async def test_no_quiet_note_without_a_recent_sweep(people, monkeypatch):
    _sweeps(monkeypatch, finished_ago=None)
    out = await _run(people)
    assert (out["sent"], out["skipped"]) == (0, 2) and people["sent"] == []
    row = DB.digest_sends.find_one({"user_id": people["users"][0]["user_id"]})
    assert row["status"] == "skipped" and row["reason"] == "no recent sweep"


@SESSION_LOOP
async def test_with_enough_findings_the_email_goes_even_without_a_fresh_sweep(people, monkeypatch):
    _sweeps(monkeypatch, finished_ago=None)
    tag = people["env"]
    DB.findings.insert_many([Finding(title=f"{tag} problem {i}", category="industry", severity=4, market="EU",
                                     summary="s", product_idea="p", source_url=f"https://eu.example.com/{tag}/{i}",
                                     status="published", published_at=utcnow() - timedelta(hours=2)).model_dump()
                             for i in range(3)])
    try:
        out = await _run(people)
        assert out["sent"] == 2 and all(tag in s["html"] for s in people["sent"])
    finally:
        DB.findings.delete_many({"title": {"$regex": f"^{tag} "}})


@SESSION_LOOP
async def test_a_service_outage_stops_the_run_and_is_recorded(people, monkeypatch):
    _sweeps(monkeypatch)

    async def down(**kw):
        raise HTTPException(503, "Email is temporarily unavailable")
    monkeypatch.setattr(digest, "send_email", down)
    out = await _run(people)
    assert out["failed"] == 1 and out["stopped"] and out["sent"] == 0
    rows = list(DB.digest_sends.find({"user_id": {"$in": [u["user_id"] for u in people["users"]]}}))
    assert [(r["status"], r["code"]) for r in rows] == [("failed", 503)]


# ---------- the routes ----------

def _request(token: str, run_id: str) -> Request:
    body = json.dumps({"run_id": run_id}).encode()

    async def receive():
        return {"type": "http.request", "body": body, "more_body": False}
    headers = [(b"authorization", f"Bearer {token}".encode()), (b"content-type", b"application/json"),
               (b"host", b"radar.example.com")]
    return Request({"type": "http", "method": "POST", "path": "/api/cron/digest", "headers": headers,
                    "query_string": b"", "scheme": "https", "server": ("radar.example.com", 443)}, receive)


@SESSION_LOOP
async def test_the_email_route_needs_the_secret_and_ignores_a_repeat(monkeypatch):
    monkeypatch.setenv("WEBHOOK_CRON_SECRET", "made-up-test-secret")
    run_id = f"test-{uuid.uuid4().hex[:8]}"
    try:
        with pytest.raises(HTTPException) as err:
            await admin.cron_digest(_request("wrong", run_id), BackgroundTasks())
        assert err.value.status_code == 401
        tasks = BackgroundTasks()
        first = await admin.cron_digest(_request("made-up-test-secret", run_id), tasks)
        assert first["accepted"] and [t.func for t in tasks.tasks] == [digest.send_daily_emails]
        again = BackgroundTasks()
        assert (await admin.cron_digest(_request("made-up-test-secret", run_id), again))["duplicate"]
        assert again.tasks == []
    finally:
        DB.cron_runs.delete_many({"run_id": {"$regex": f"{run_id}$"}})


@SESSION_LOOP
async def test_the_sweep_route_sends_no_email(monkeypatch):
    monkeypatch.setenv("WEBHOOK_CRON_SECRET", "made-up-test-secret")

    async def no_sweep():
        return {"id": "busy"}
    monkeypatch.setattr(admin, "running_sweep", no_sweep)  # pretend one runs, so nothing starts
    run_id = f"test-{uuid.uuid4().hex[:8]}"
    try:
        tasks = BackgroundTasks()
        out = await admin.cron_sweep(_request("made-up-test-secret", run_id), tasks)
        assert out["skipped"] and tasks.tasks == []
    finally:
        DB.cron_runs.delete_many({"run_id": {"$regex": f"{run_id}$"}})
