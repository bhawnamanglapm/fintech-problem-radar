"""Pre-scaffolded pytest fixtures for the FastAPI backend.

Tests hit the live uvicorn process managed by supervisor (not an in-process ASGI app), so
the app under test is the same one the frontend and Playwright see. Do NOT re-create this
file — add app-specific fixtures below the marker at the bottom.
"""

import os

import httpx
import pytest
import pytest_asyncio

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8001")
API_URL = f"{BACKEND_URL}/api"


def api_url(path: str = "") -> str:
    """Absolute URL for an /api route: api_url("/status") -> http://localhost:8001/api/status."""
    return f"{API_URL}{path}"


@pytest.fixture(scope="session")
def backend_url() -> str:
    return BACKEND_URL


@pytest.fixture
def client():
    """Sync httpx client rooted at /api — the default for endpoint tests.

    Example:
        def test_status(client):
            assert client.get("/status").status_code == 200
    """
    with httpx.Client(base_url=API_URL, timeout=30.0) as c:
        yield c


@pytest_asyncio.fixture
async def aclient():
    """Async variant, for tests that also await motor/backend helpers directly."""
    async with httpx.AsyncClient(base_url=API_URL, timeout=30.0) as c:
        yield c


# --- app-specific fixtures below this line ---

LOCAL_LIMITS = r"^(link|verify|pw|unsub|one-click)-ip:(127\.0\.0\.1|::1):"


@pytest.fixture(scope="session", autouse=True)
def fresh_local_rate_limits():
    """Limits per network address (sign-in, unsubscribe) are counted in the database for up to an hour, so test runs
    from this computer would add up and hit them. Each run starts the counts for the local addresses from zero;
    other addresses, and the limits per email or per account, are left alone."""
    from pathlib import Path

    from dotenv import dotenv_values
    from pymongo import MongoClient

    env = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
    with MongoClient(env["MONGO_URL"]) as mongo:
        mongo[env["DB_NAME"]].auth_hits.delete_many({"id": {"$regex": LOCAL_LIMITS}})
    yield


@pytest.fixture(autouse=True)
def offline_source_check(monkeypatch):
    """Sweeps in tests never open real web pages or call the AI to check claims: the source page check (F4.1)
    always passes, without a date, and the claim check (F4.2) always passes. A test that wants another answer
    patches lib.sweep.check_source or lib.sweep.check_claims again; tests/test_checks.py and tests/test_claims.py
    test the real checks with a pretend network and a pretend AI."""
    import lib.sweep as sweep
    from lib.checks import ClaimResult, SourceResult

    async def passed(url, ai_date, today, **kw):
        return SourceResult("passed", "pretend check (tests)", 200, None, url, "pretend page text")

    async def claims_ok(finding, text, url):
        return ClaimResult("passed", "pretend claim check (tests)", [], "pretend-model")

    monkeypatch.setattr(sweep, "check_source", passed)
    monkeypatch.setattr(sweep, "check_claims", claims_ok)


@pytest.fixture(autouse=True)
def caught_alerts(monkeypatch):
    """Failure alerts (F11.1a) raised inside a test, such as by a sweep whose pretend AI finds nothing, are kept in
    this list instead of being saved or emailed. tests/test_monitoring.py puts the real raise_alert back."""
    import lib.monitoring as monitoring

    caught: list[dict] = []

    async def catch(key, kind, subject, lines):
        caught.append({"key": key, "kind": kind, "subject": subject, "lines": lines})
        return True

    monkeypatch.setattr(monitoring, "raise_alert", catch)
    return caught


LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "[::1]"}


def _http_libraries() -> list:
    """httpx, and httpx2, which the Anthropic SDK uses for its own requests."""
    libs = [httpx]
    try:
        import httpx2
        libs.append(httpx2)
    except ImportError:
        pass
    return libs


_HTTP_LIBRARIES = _http_libraries()


class RealNetworkBlocked(RuntimeError):
    """A test tried to reach a service on the internet (F12.1c)."""


@pytest.fixture(autouse=True)
def no_real_network(request, monkeypatch):
    """Tests never reach the internet: no real AI, email, payment or sign-in service, and no real web page (F12.1c).
    Only the local backend and database are allowed. Fakes stay possible: httpx.MockTransport and patched clients
    never reach these real transports. The paid tests (marked `paid`) are left alone; they only run when asked."""
    if request.node.get_closest_marker("paid"):
        return

    def guard(url) -> None:
        host = url.host if hasattr(url, "host") else ""
        if host not in LOCAL_HOSTS:
            raise RealNetworkBlocked(f"tests must not reach {host}; use a fake (see tests/README.md)")

    for lib in _HTTP_LIBRARIES:
        real_sync, real_async = lib.HTTPTransport.handle_request, lib.AsyncHTTPTransport.handle_async_request

        def sync_send(self, req, _real=real_sync):
            guard(req.url)
            return _real(self, req)

        async def async_send(self, req, _real=real_async):
            guard(req.url)
            return await _real(self, req)

        monkeypatch.setattr(lib.HTTPTransport, "handle_request", sync_send)
        monkeypatch.setattr(lib.AsyncHTTPTransport, "handle_async_request", async_send)
