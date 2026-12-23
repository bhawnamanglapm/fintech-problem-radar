"""The built React site served from the same address as /api (how it runs on Render).

These need frontend/dist (run `yarn build` in frontend) and a backend started after it was built;
they skip otherwise.
"""

import os
from pathlib import Path

import httpx
import pytest

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8001")

SITE_DIR = Path(__file__).resolve().parents[2] / "frontend" / "dist"


def _get(path: str) -> httpx.Response:
    # Sent raw so httpx doesn't tidy "../" out of the path before it reaches the server.
    with httpx.Client(base_url=BACKEND_URL, timeout=10) as http:
        return http.send(http.build_request("GET", BACKEND_URL + path))


@pytest.fixture(scope="module", autouse=True)
def site_is_served():
    if not (SITE_DIR / "index.html").is_file():
        pytest.skip("frontend/dist not built")
    if "text/html" not in _get("/").headers.get("content-type", ""):
        pytest.skip("backend was started before frontend/dist existed")


@pytest.mark.parametrize("path", ["/", "/live", "/auth/verify?token=x", "/finding/abc"])
def test_pages_get_the_app(path):
    r = _get(path)
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert '<div id="root">' in r.text
    assert r.headers["cache-control"] == "no-cache"


def test_static_file_is_served():
    r = _get("/favicon.svg")
    assert r.status_code == 200
    assert "svg" in r.headers["content-type"]


def test_hashed_assets_are_cached():
    asset = next((SITE_DIR / "assets").glob("*.js"))
    r = _get(f"/assets/{asset.name}")
    assert r.status_code == 200
    assert "immutable" in r.headers["cache-control"]


@pytest.mark.parametrize("path", ["/api/nope", "/api", "/api/auth/nope"])
def test_unknown_api_path_is_json_404(path):
    r = _get(path)
    assert r.status_code == 404
    assert r.headers["content-type"].startswith("application/json")


def test_api_still_answers():
    r = _get("/api/")
    assert r.status_code == 200
    assert r.json() == {"message": "Fintech Problem Radar API"}


@pytest.mark.parametrize("path", ["/../backend/.env", "/..%2fbackend%2f.env", "/%2e%2e/%2e%2e/backend/server.py",
                                  "/..%5cbackend%5c.env", "/C:/Windows/win.ini"])
def test_files_outside_the_site_are_not_served(path):
    r = _get(path)
    # Either refused or answered with the app page; never the file itself.
    assert r.status_code != 200 or '<div id="root">' in r.text
    assert "MONGO_URL" not in r.text and "load_dotenv" not in r.text
