"""Browser tests of the main journeys (F12.2), driven by Playwright in the Chrome already on this computer.

Needs the backend on 8001, started with empty AI and email keys as for the backend tests. The site is opened from
the Vite dev server on 3000 (started here if it isn't running), because the backend accepts sign-in requests only
from APP_URL. E2E_BASE_URL points the tests at another address, such as the CI build.

Every test makes its own people and findings straight in the database and removes them afterwards. The browser
never reaches the internet: a finding's source page is answered by a stand-in page, and other outside requests
are refused.
"""

import hashlib
import os
import secrets
import socket
import subprocess
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from playwright.sync_api import Page, expect, sync_playwright
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from models.schemas import Finding  # noqa: E402

ENV = {**dotenv_values(ROOT / "backend" / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
BASE_URL = os.environ.get("E2E_BASE_URL", "http://localhost:3000").rstrip("/")
API_URL = os.environ.get("BACKEND_URL", "http://localhost:8001").rstrip("/") + "/api"
SOURCE_HOST = "source.example"  # every test finding links here; the browser gets a stand-in page

expect.set_options(timeout=10_000)


def _listening(port: int) -> bool:
    """True when something accepts connections on localhost:port, over IPv4 or IPv6 (Vite on Windows uses ::1)."""
    for family, kind, proto, _, address in socket.getaddrinfo("localhost", port, type=socket.SOCK_STREAM):
        with socket.socket(family, kind, proto) as s:
            s.settimeout(0.5)
            if s.connect_ex(address) == 0:
                return True
    return False


def _stop(process: subprocess.Popen) -> None:
    if os.name == "nt":  # yarn starts node as a child; end the whole tree
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True)
    else:
        process.terminate()


@pytest.fixture(scope="session")
def site():
    """The address the browser opens. Starts the Vite dev server on 3000 when needed, and stops it after."""
    try:
        httpx.get(f"{API_URL}/", timeout=5).raise_for_status()
    except httpx.HTTPError:
        pytest.exit("Start the backend on 8001 first (see tests/e2e/README.md)", returncode=2)
    # sign-in and unsubscribe limits count per network address in the database, so earlier runs from this
    # computer would add up: start the local addresses' counts from zero
    DB.auth_hits.delete_many({"id": {"$regex": r"^(link|verify|pw|unsub|one-click)-ip:(127\.0\.0\.1|::1):"}})
    started = None
    if "E2E_BASE_URL" not in os.environ and not _listening(3000):
        yarn = "yarn.cmd" if os.name == "nt" else "yarn"
        started = subprocess.Popen([yarn, "dev", "--port", "3000", "--strictPort"], cwd=ROOT / "frontend",
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(60):
            if _listening(3000):
                break
            time.sleep(0.5)
        else:
            _stop(started)
            pytest.exit("The Vite dev server did not start on 3000", returncode=2)
    yield BASE_URL
    if started:
        _stop(started)


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel=os.environ.get("E2E_BROWSER_CHANNEL", "chrome"),
                              headless=os.environ.get("E2E_HEADED") != "1")
        yield b
        b.close()


def _offline(route):
    """Outside requests from the page: a stand-in for a finding's source, nothing for anything else."""
    url = route.request.url
    if f"//{SOURCE_HOST}/" in url:
        route.fulfill(status=200, content_type="text/html", body="<title>Stand-in source page</title><h1>Source</h1>")
    else:
        route.abort()


@pytest.fixture
def page(browser, site) -> Page:
    context = browser.new_context(base_url=site, viewport={"width": 1280, "height": 900})
    context.route(lambda url: not url.startswith(("http://localhost", "http://127.0.0.1", site)), _offline)
    # Answer the analytics question up front, so its banner doesn't cover the page (F10.2). Even a "no" sends a
    # bare count, so the browser answers those itself: test visits never reach the product numbers.
    context.add_init_script("localStorage.setItem('radar_analytics', 'no')")
    context.route("**/api/events", lambda route: route.fulfill(status=204))
    pg = context.new_page()
    yield pg
    context.close()


# ---------- people ----------

def new_email(kind: str) -> str:
    return f"e2e-{kind}-{uuid.uuid4().hex[:10]}@example.com"


def email_link(email: str) -> str:
    """The sign-in link the email would have carried: a one-time token stored the way the backend stores it."""
    token = secrets.token_urlsafe(32)
    DB.login_tokens.insert_one({"token_hash": hashlib.sha256(token.encode()).hexdigest(), "email": email,
                                "expires_at": datetime.now(timezone.utc) + timedelta(minutes=15)})
    return f"/auth/verify?token={token}"


def follow_link(page: Page, email: str) -> None:
    page.goto(email_link(email))
    page.get_by_test_id("auth-verify-button").click()
    page.wait_for_url("**/live**")


@pytest.fixture
def people():
    """Remembers every email a test signs in with; removes those accounts and their data afterwards."""
    emails: list[str] = []
    yield emails
    for email in emails:
        user = DB.users.find_one({"email": email})
        if user:
            uid = user["user_id"]
            for name in ("sessions", "saved_views", "saved_findings", "sent_findings", "digest_sends", "votes",
                         "events"):
                DB[name].delete_many({"user_id": uid})
            DB.auth_hits.delete_many({"id": {"$regex": uid}})
            DB.users.delete_one({"_id": user["_id"]})
        DB.login_tokens.delete_many({"email": email})
        DB.auth_hits.delete_many({"id": {"$regex": email.replace(".", r"\.")}})


@pytest.fixture
def editor(page, people) -> str:
    email = new_email("editor")
    people.append(email)
    follow_link(page, email)
    DB.users.update_one({"email": email}, {"$set": {"role": "admin"}})
    return email


# ---------- findings ----------

@pytest.fixture
def findings():
    """Makes findings for one test, all titled with one tag; removes them, their history and problem groups
    afterwards."""
    tag = f"e2e{uuid.uuid4().hex[:8]}"
    made: list[str] = []

    def make(category="outage", status="published", demo=False, **over) -> Finding:
        now = datetime.now(timezone.utc)
        fields = dict(title=f"{tag} {category} card payments declined", category=category, severity=4,
                      market="UK", confidence="reported", buyer="Payments teams (head of payments)",
                      companies=[f"Example {category} Bank"], summary=f"Card payments failed for {category} customers.",
                      impact="Shops lost sales.", who_affected="Online shoppers.", product_idea="A failover router",
                      product_idea_detail="Routes payments to a second processor.",
                      source_url=f"https://{SOURCE_HOST}/{tag}/{category}", source_name="Example News",
                      published_date=now.strftime("%Y-%m-%d"), status=status, is_demo=demo,
                      check_reasons=[] if status == "published" else ["sensitive: fraud (words: scam)"])
        if status == "published":
            fields["published_at"] = now
        f = Finding(**{**fields, **over})
        DB.findings.insert_one(f.model_dump())
        made.append(f.id)
        return f

    make.tag = tag
    yield make
    groups = [g for g in DB.findings.distinct("group_id", {"id": {"$in": made}}) if g]
    DB.problem_groups.delete_many({"$or": [{"id": {"$in": groups}}, {"problem": {"$regex": tag}}]})
    DB.findings.delete_many({"id": {"$in": made}})
    DB.finding_reviews.delete_many({"finding_id": {"$in": made}})
    DB.error_reports.delete_many({"finding_id": {"$in": made}})
