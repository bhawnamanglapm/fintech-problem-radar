"""The app's own sign-in (F1.6), tested against the running backend (see conftest.py).

Sign-in links normally arrive by email, so the tests put a known link token straight into MongoDB, as the
backend would, and then use it through the API.
"""

import hashlib
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

from tests.conftest import API_URL

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
ADMIN_EMAIL = (ENV.get("ADMIN_EMAIL") or "").split(",")[0].strip().lower()
LOCAL_IPS = ("127.0.0.1", "::1")


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _new_email() -> str:
    return f"auth-test-{uuid.uuid4().hex[:10]}@example.com"


@pytest.fixture(autouse=True)
def _clean_rate_limits():
    # Counters per network address would otherwise build up across test runs from this computer.
    DB.auth_hits.delete_many({"id": {"$regex": f"^(link|verify|pw)-ip:({'|'.join(LOCAL_IPS)}):"}})
    yield


@pytest.fixture
def emails():
    made: list[str] = []
    yield made
    for email in made:
        user = DB.users.find_one({"email": email})
        if user:
            DB.sessions.delete_many({"user_id": user["user_id"]})
            DB.users.delete_one({"_id": user["_id"]})
        DB.login_tokens.delete_many({"email": email})
        DB.auth_hits.delete_many({"id": {"$regex": f"^(link|pw)-email:{email}:"}})


def _client() -> httpx.Client:
    return httpx.Client(base_url=API_URL, timeout=30.0)


def _sign_in_by_link(client: httpx.Client, email: str) -> str:
    token = secrets.token_urlsafe(32)
    DB.login_tokens.insert_one({"token_hash": _hash(token), "email": email,
                                "expires_at": datetime.now(timezone.utc) + timedelta(minutes=15)})
    r = client.post("/auth/verify", json={"token": token})
    assert r.status_code == 200, r.text
    return token


def test_signed_out_session():
    with _client() as c:
        body = c.get("/auth/session").json()
        assert body["signed_in"] is False and body["email"] is None
        assert c.get("/me").status_code == 401


def test_link_request_never_says_whether_an_account_exists(emails):
    email = _new_email(); emails.append(email)
    with _client() as c:
        r = c.post("/auth/link", json={"email": email})
        assert r.status_code == 200
        assert "sign-in link" in r.json()["message"]
    assert DB.login_tokens.count_documents({"email": email}) == 1


def test_link_signs_in_once_and_creates_the_account(emails):
    email = _new_email(); emails.append(email)
    with _client() as c:
        token = _sign_in_by_link(c, email)
        me = c.get("/me").json()
        assert me["email"] == email and me["role"] == "member"
        assert c.get("/auth/session").json() == {"signed_in": True, "email": email,
                                                   "google_enabled": c.get("/auth/session").json()["google_enabled"]}
        assert c.post("/auth/verify", json={"token": token}).status_code == 400  # used up
    stored = DB.users.find_one({"email": email})
    assert stored and "password_hash" not in stored


def test_session_cookie_is_http_only(emails):
    email = _new_email(); emails.append(email)
    token = secrets.token_urlsafe(32)
    DB.login_tokens.insert_one({"token_hash": _hash(token), "email": email,
                                "expires_at": datetime.now(timezone.utc) + timedelta(minutes=15)})
    r = httpx.post(f"{API_URL}/auth/verify", json={"token": token})
    cookie = r.headers["set-cookie"].lower()
    assert "radar_session=" in cookie and "httponly" in cookie and "samesite=lax" in cookie


def test_expired_link_is_refused(emails):
    email = _new_email(); emails.append(email)
    token = secrets.token_urlsafe(32)
    DB.login_tokens.insert_one({"token_hash": _hash(token), "email": email,
                                "expires_at": datetime.now(timezone.utc) - timedelta(minutes=1)})
    with _client() as c:
        assert c.post("/auth/verify", json={"token": token}).status_code == 400
        assert c.get("/me").status_code == 401


def test_logout_ends_the_session(emails):
    email = _new_email(); emails.append(email)
    with _client() as c:
        _sign_in_by_link(c, email)
        assert c.get("/me").status_code == 200
        assert c.post("/auth/logout").status_code == 200
        assert c.get("/me").status_code == 401


def test_password_set_then_sign_in(emails):
    email = _new_email(); emails.append(email)
    password = "correct horse battery"
    with _client() as c:
        _sign_in_by_link(c, email)
        assert c.put("/auth/password", json={"password": "short"}).status_code == 422
        assert c.put("/auth/password", json={"password": password}).status_code == 200
        c.post("/auth/logout")
    stored = DB.users.find_one({"email": email})["password_hash"]
    assert stored.startswith("scrypt$") and password not in stored
    with _client() as c:
        assert c.post("/auth/password", json={"email": email.upper(), "password": password}).status_code == 200
        assert c.get("/me").json()["email"] == email


def test_new_password_signs_out_other_browsers(emails):
    email = _new_email(); emails.append(email)
    with _client() as a, _client() as b:
        _sign_in_by_link(a, email)
        _sign_in_by_link(b, email)
        assert a.put("/auth/password", json={"password": "a new long password"}).status_code == 200
        assert a.get("/me").status_code == 200
        assert b.get("/me").status_code == 401


def test_wrong_password_is_refused_then_rate_limited(emails):
    email = _new_email(); emails.append(email)
    with _client() as c:
        _sign_in_by_link(c, email)
        c.put("/auth/password", json={"password": "the right password"})
        c.post("/auth/logout")
        codes = [c.post("/auth/password", json={"email": email, "password": "a wrong password"}).status_code
                 for _ in range(11)]
    assert codes[:10] == [401] * 10
    assert codes[10] == 429


def test_password_for_an_account_without_one_is_refused(emails):
    email = _new_email(); emails.append(email)
    with _client() as c:
        _sign_in_by_link(c, email)
        c.post("/auth/logout")
        assert c.post("/auth/password", json={"email": email, "password": "anything at all"}).status_code == 401


def test_admin_routes(emails):
    with _client() as c:
        assert c.get("/users").status_code == 401  # signed out
        email = _new_email(); emails.append(email)
        _sign_in_by_link(c, email)
        assert c.get("/users").status_code == 403  # a member


@pytest.mark.skipif(not ADMIN_EMAIL, reason="ADMIN_EMAIL is not set in backend/.env")
def test_admin_email_gets_the_admin_role():
    existed = DB.users.find_one({"email": ADMIN_EMAIL}) is not None
    try:
        with _client() as c:
            _sign_in_by_link(c, ADMIN_EMAIL)
            assert c.get("/me").json()["role"] == "admin"
            assert c.get("/users").status_code == 200
            c.post("/auth/logout")
    finally:
        if not existed:
            user = DB.users.find_one({"email": ADMIN_EMAIL})
            if user:
                DB.sessions.delete_many({"user_id": user["user_id"]})
                DB.users.delete_one({"_id": user["_id"]})


def test_request_from_another_site_is_refused():
    with _client() as c:
        r = c.post("/auth/link", json={"email": _new_email()}, headers={"Origin": "https://evil.example"})
        assert r.status_code == 403


def test_bad_email_is_rejected():
    with _client() as c:
        assert c.post("/auth/link", json={"email": "not-an-email"}).status_code == 422


def _google_on() -> bool:
    return httpx.get(f"{API_URL}/auth/session").json()["google_enabled"]


def test_google_hidden_when_not_set_up():
    if _google_on():
        pytest.skip("Google sign-in is set up on this backend")
    assert httpx.get(f"{API_URL}/auth/google/start").status_code == 404


def test_google_start_and_bad_returns():
    if not _google_on():
        pytest.skip("GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET are not set")
    with _client() as c:
        r = c.get("/auth/google/start")
        assert r.status_code == 302
        to = httpx.URL(r.headers["location"])
        assert to.host == "accounts.google.com"
        q = to.params
        assert q["code_challenge_method"] == "S256" and q["scope"] == "openid email"
        assert q["state"] and q["nonce"] and q["code_challenge"]
        assert c.cookies.get("radar_oauth") == q["state"]
        failed = "/sign-in?error=google"
        # The right state with a code Google never issued: turned away, and the state is used up.
        assert c.get("/auth/google/callback", params={"state": q["state"], "code": "fake"}).headers["location"].endswith(failed)
        assert DB.oauth_states.count_documents({"state": q["state"]}) == 0
        assert c.get("/me").status_code == 401
        # A state that doesn't match this browser's cookie is turned away before anything else.
        c.get("/auth/google/start")
        assert c.get("/auth/google/callback", params={"state": "wrong", "code": "x"}).headers["location"].endswith(failed)
        assert "radar_oauth" not in c.cookies
