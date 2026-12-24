"""Rules not tested elsewhere (F12.1a), and the guard that keeps every test off the internet (F12.1c). Free."""

import httpx
import pytest
from anthropic import APIConnectionError, AsyncAnthropic

import emailer
from lib.sweep import _parse_items
from models.schemas import is_iso_date
from tests.conftest import RealNetworkBlocked

SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")


# ---------- reading the AI's answer ----------

@pytest.mark.parametrize("text,items", [
    ('[{"title": "a"}, {"title": "b"}]', [{"title": "a"}, {"title": "b"}]),
    ('Here are the findings:\n```json\n[{"title": "a"}]\n```\nDone.', [{"title": "a"}]),  # prose and fences
    ("[]", []),                                                                                # nothing found is fine
    ('[{"title": "a"}, "stray text", 3, null]', [{"title": "a"}]),                            # non-objects dropped
])
def test_the_ai_answer_is_read_from_its_json_array(text, items):
    assert _parse_items(text) == items


@pytest.mark.parametrize("text", ["", "No findings today.", '{"title": "a"}', '[{"title": "a",]', "] backwards ["])
def test_an_answer_without_a_readable_array_is_none(text):
    assert _parse_items(text) is None  # the sweep retries the category once, then marks it failed


# ---------- dates ----------

@pytest.mark.parametrize("value,ok", [
    ("2026-12-24", True), ("2024-02-29", True),                      # a leap day
    ("2026-02-29", False), ("2026-13-01", False), ("2026-12-32", False),
    ("24-12-2026", False), ("2026-1-5", False), ("2026-12-24T10:00", False), ("Dec 2026", False), ("null", False),
])
def test_only_real_calendar_dates_count(value, ok):
    assert is_iso_date(value) is ok


# ---------- no test reaches the internet (F12.1c) ----------

def test_a_plain_request_to_the_internet_is_blocked():
    with pytest.raises(RealNetworkBlocked):
        httpx.get("https://example.com/")


def test_the_local_backend_is_still_reachable(client):
    assert client.get("/").status_code == 200


@SESSION_LOOP
async def test_a_forgotten_ai_fake_cannot_reach_the_ai():
    ai = AsyncAnthropic(api_key="test-not-a-real-key", max_retries=0)
    with pytest.raises(APIConnectionError) as e:
        await ai.messages.create(model="claude-haiku-5-5", max_tokens=10, messages=[{"role": "user", "content": "hi"}])
    assert isinstance(e.value.__cause__, RealNetworkBlocked)


@SESSION_LOOP
async def test_a_forgotten_email_fake_cannot_send_email(monkeypatch):
    monkeypatch.setenv("RESEND_API_KEY", "re_test_not_real")
    monkeypatch.setenv("EMAIL_FROM", "Radar <radar@example.com>")
    with pytest.raises(RealNetworkBlocked):
        await emailer.send_email(to=["someone@example.com"], subject="Hello", html="<p>Hi</p>")


def test_a_mock_transport_is_still_allowed():
    with httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"ok": True}))) as c:
        assert c.get("https://api.resend.com/emails").json() == {"ok": True}
