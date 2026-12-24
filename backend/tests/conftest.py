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
