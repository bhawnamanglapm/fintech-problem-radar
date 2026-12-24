"""emailer.send_email against a fake Resend: no network, no live server needed."""

import json

import httpx
import pytest
from fastapi import HTTPException

import emailer

REAL_ASYNC_CLIENT = httpx.AsyncClient
HTML = '<p>Hello. <a href="https://example.com/live">Open the board</a></p>'


@pytest.fixture
def resend(monkeypatch):
    """Answers Resend calls from a list of (status, body, headers); records every request."""
    calls: list[httpx.Request] = []
    replies: list[tuple[int, dict, dict]] = []
    waits: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        status, body, headers = replies.pop(0)
        return httpx.Response(status, json=body, headers=headers)

    monkeypatch.setattr(emailer.httpx, "AsyncClient",
                        lambda **kw: REAL_ASYNC_CLIENT(transport=httpx.MockTransport(handler), **kw))

    async def no_sleep(seconds):
        waits.append(seconds)

    monkeypatch.setattr(emailer.asyncio, "sleep", no_sleep)
    monkeypatch.setenv("RESEND_API_KEY", "re_test_key")
    monkeypatch.setenv("EMAIL_FROM", "Radar <radar@example.com>")
    monkeypatch.delenv("EMAIL_REPLY_TO", raising=False)

    class Fake:
        pass

    fake = Fake()
    fake.calls, fake.replies, fake.waits = calls, replies, waits
    return fake


async def _send(**kw):
    return await emailer.send_email(to=["person@example.com"], subject="Hi", html=HTML, **kw)


async def test_request_shape(resend, monkeypatch):
    monkeypatch.setenv("EMAIL_REPLY_TO", "help@example.com")
    resend.replies.append((200, {"id": "email-1"}, {}))
    assert await _send(idempotency_key="digest-u1-run1") == "email-1"
    req = resend.calls[0]
    assert req.method == "POST" and str(req.url) == "https://api.resend.com/emails"
    assert req.headers["authorization"] == "Bearer re_test_key"
    assert req.headers["idempotency-key"] == "digest-u1-run1"
    assert req.headers["user-agent"] == "fintech-problem-radar"
    body = json.loads(req.content)
    assert body == {"from": "Radar <radar@example.com>", "to": ["person@example.com"], "subject": "Hi",
                    "html": HTML, "reply_to": "help@example.com"}


async def test_no_reply_to_or_key_unless_given(resend):
    resend.replies.append((200, {"id": "email-2"}, {}))
    await _send()
    req = resend.calls[0]
    assert "idempotency-key" not in req.headers
    assert "reply_to" not in json.loads(req.content)


@pytest.mark.parametrize("missing", ["RESEND_API_KEY", "EMAIL_FROM"])
async def test_not_configured(resend, monkeypatch, missing):
    monkeypatch.delenv(missing)
    with pytest.raises(HTTPException) as e:
        await _send()
    assert e.value.status_code == 503 and resend.calls == []


async def test_rate_limit_is_retried_once(resend):
    resend.replies += [(429, {"name": "rate_limit_exceeded", "message": "slow down"}, {"retry-after": "2"}),
                       (200, {"id": "email-3"}, {})]
    assert await _send() == "email-3"
    assert len(resend.calls) == 2 and resend.waits == [2.0]


async def test_rate_limit_twice_gives_429(resend):
    resend.replies += [(429, {"name": "rate_limit_exceeded"}, {"retry-after": "60"})] * 2
    with pytest.raises(HTTPException) as e:
        await _send()
    assert e.value.status_code == 429 and len(resend.calls) == 2
    assert resend.waits == [emailer.MAX_RETRY_WAIT]  # a long retry-after is capped


async def test_quota_stops_without_retry(resend):
    resend.replies.append((429, {"name": "daily_quota_exceeded", "message": "quota"}, {}))
    with pytest.raises(HTTPException) as e:
        await _send()
    assert e.value.status_code == 503 and len(resend.calls) == 1


@pytest.mark.parametrize("status,name", [(401, "missing_api_key"), (403, "validation_error"), (403, "restricted_api_key")])
async def test_refused_means_misconfigured(resend, status, name):
    resend.replies.append((status, {"name": name, "message": "The domain is not verified"}, {}))
    with pytest.raises(HTTPException) as e:
        await _send()
    assert e.value.status_code == 503


async def test_same_key_already_sent(resend):
    resend.replies.append((409, {"name": "invalid_idempotent_request"}, {}))
    assert await _send(idempotency_key="welcome-u1") == ""


@pytest.mark.parametrize("status,expected", [(422, 422), (400, 422), (500, 502), (503, 502)])
async def test_other_errors(resend, status, expected):
    resend.replies.append((status, {"name": "x", "message": "y"}, {}))
    with pytest.raises(HTTPException) as e:
        await _send()
    assert e.value.status_code == expected


async def test_network_error_gives_502(monkeypatch, resend):
    def boom(request):
        raise httpx.ConnectError("down")

    monkeypatch.setattr(emailer.httpx, "AsyncClient",
                        lambda **kw: REAL_ASYNC_CLIENT(transport=httpx.MockTransport(boom), **kw))
    with pytest.raises(HTTPException) as e:
        await _send()
    assert e.value.status_code == 502


async def test_guard_still_blocks_plain_http_links(resend):
    with pytest.raises(ValueError):
        await emailer.send_email(to=["person@example.com"], subject="Hi", html='<a href="http://example.com">x</a>')
    assert resend.calls == []


async def test_plain_text_and_email_headers_go_in_the_body(resend):
    # F8.1 plain-text version; F8.3c one-click unsubscribe goes in Resend's "headers" field, not the HTTP headers
    resend.replies.append((200, {"id": "email-2"}, {}))
    one_click = {"List-Unsubscribe": "<https://example.com/api/unsubscribe/one-click?token=abc>",
                 "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}
    await _send(text="Hello.", email_headers=one_click)
    body = json.loads(resend.calls[0].content)
    assert body["text"] == "Hello." and body["headers"] == one_click
    assert "list-unsubscribe" not in resend.calls[0].headers
