"""The source page check (F4.1): open a link safely, confirm the page's date, and decide passed, review or
rejected. No real internet: pages come from an httpx mock transport and host names from a pretend lookup."""

import asyncio
import json
import os
import re
import socket
import uuid
from datetime import date, timedelta
from functools import partial
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

import lib.checks as checks
import lib.sweep as sweep
from lib.checks import SourceResult, check_source, fetch_page, page_date, unsafe_address
from models.schemas import Finding, utcnow
from tests.conftest import API_URL
from tests.test_dedupe import _item, _store_earlier

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
SESSION_LOOP = pytest.mark.asyncio(loop_scope="session")
TODAY = date(2026, 12, 24)
PUBLIC_IP = "93.184.216.34"


def days_ago(n: int) -> str:
    return (TODAY - timedelta(days=n)).isoformat()


def html(day: str | None = None, extra: str = "") -> str:
    meta = f'<meta property="article:published_time" content="{day}T09:00:00+00:00">' if day else ""
    return f"<html><head><title>t</title>{meta}</head><body>{extra}<p>story</p></body></html>"


def network(pages: dict, addresses: dict | None = None):
    """A pretend internet. pages: 'host/path' -> httpx.Response or a function of the request.
    addresses: host -> list of IPs (default: one public IP)."""
    addresses = addresses or {}
    seen = []

    async def resolver(host):
        return addresses.get(host, [PUBLIC_IP])

    async def handler(request: httpx.Request):
        seen.append(request)
        key = request.headers["host"] + request.url.path
        page = pages.get(key)
        if page is None:
            return httpx.Response(404, text="not here")
        if callable(page):
            page = page(request)
            if asyncio.iscoroutine(page):
                page = await page
        return page

    fetch = partial(fetch_page, resolver=resolver, transport=httpx.MockTransport(handler))
    return fetch, seen


def ok(body: str, ctype: str = "text/html; charset=utf-8", status: int = 200, **headers):
    return httpx.Response(status, content=body.encode(), headers={"content-type": ctype, **headers})


async def check(url, pages, ai_date=None, addresses=None, **kw) -> SourceResult:
    fetch, _ = network(pages, addresses)
    return await check_source(url, ai_date, TODAY, fetch=fetch, **kw)


# ---------- opening a page safely (F4.1a) ----------

@pytest.mark.parametrize("addr", ["127.0.0.1", "10.1.2.3", "172.16.0.1", "192.168.1.1", "169.254.169.254",
                                  "100.64.0.1", "0.0.0.0", "224.0.0.1", "::1", "fe80::1", "fc00::1",
                                  "::ffff:127.0.0.1", "::ffff:10.0.0.1", "not-an-ip"])
def test_private_and_odd_addresses_are_unsafe(addr):
    assert unsafe_address(addr)


@pytest.mark.parametrize("addr", ["93.184.216.34", "8.8.8.8", "2606:4700::1111"])
def test_public_addresses_are_fine(addr):
    assert not unsafe_address(addr)


async def test_a_name_pointing_into_a_private_network_is_refused():
    r = await check("https://news.example/a", {"news.example/a": ok(html(days_ago(1)))},
                    addresses={"news.example": [PUBLIC_IP, "10.0.0.5"]})
    assert r.outcome == "rejected" and "private network" in r.reason


@pytest.mark.parametrize("url", ["http://127.0.0.1/admin", "http://[::1]/", "http://169.254.169.254/latest/meta-data"])
async def test_address_literals_go_through_the_real_lookup_and_are_refused(url):
    r = await check_source(url, None, TODAY)  # the real resolver: an address literal needs no network
    assert r.outcome == "rejected" and "private network" in r.reason


@pytest.mark.parametrize("url", ["ftp://news.example/a", "https://news.example:8443/a", "http://news.example:22/a",
                                 "https://user:pw@news.example/a", "https://news.example:99999/a", "javascript:alert(1)"])
async def test_other_schemes_ports_and_logins_are_refused(url):
    r = await check(url, {"news.example/a": ok(html(days_ago(1)))})
    assert r.outcome == "rejected"


async def test_the_request_goes_to_the_checked_address_with_the_real_host_name():
    fetch, seen = network({"news.example/a": ok(html(days_ago(1)))})
    r = await check_source("https://news.example/a?x=1", None, TODAY, fetch=fetch)
    assert r.outcome == "passed"
    assert [q.url.path for q in seen] == ["/robots.txt", "/a"]
    req = seen[1]
    assert req.url.host == PUBLIC_IP and req.headers["host"] == "news.example" and req.url.query == b"x=1"
    assert req.extensions.get("sni_hostname") == "news.example"
    assert "source-link-check" in req.headers["user-agent"]


async def test_a_redirect_into_a_private_network_is_refused():
    pages = {"news.example/a": httpx.Response(302, headers={"location": "http://internal.example/secret"}),
             "internal.example/secret": ok(html(days_ago(1)))}
    r = await check("https://news.example/a", pages, addresses={"internal.example": ["10.0.0.5"]})
    assert r.outcome == "rejected" and "internal.example" in r.reason


async def test_redirects_are_followed_and_the_final_address_kept():
    pages = {"news.example/a": httpx.Response(301, headers={"location": "/b"}),
             "news.example/b": ok(html(days_ago(2)))}
    r = await check("https://news.example/a", pages)
    assert (r.outcome, r.final_url) == ("passed", "https://news.example/b")


async def test_more_than_five_redirects_goes_to_review():
    pages = {f"news.example/{i}": httpx.Response(302, headers={"location": f"/{i + 1}"}) for i in range(10)}
    r = await check("https://news.example/0", pages)
    assert r.outcome == "review" and "redirects" in r.reason


async def test_a_host_name_that_does_not_exist_is_a_dead_link(monkeypatch):
    def nothing(*a, **k):
        raise socket.gaierror(socket.EAI_NONAME, "not known")
    monkeypatch.setattr(checks.socket, "getaddrinfo", nothing)
    r = await check_source("https://no-such-site.example/a", None, TODAY)
    assert r.outcome == "rejected" and "dead link" in r.reason


async def test_a_page_that_will_not_connect_goes_to_review():
    def refuse(request):
        raise httpx.ConnectError("connection refused")
    r = await check("https://news.example/a", {"news.example/a": refuse})
    assert r.outcome == "review" and "ConnectError" in r.reason


async def test_a_big_page_is_cut_off_but_still_checked():
    body = html(days_ago(3), extra="x" * 3_000_000)
    fetch, _ = network({"news.example/a": ok(body)})
    page = await fetch("https://news.example/a")
    assert len(page.text) <= checks.MAX_BYTES
    assert (await check_source("https://news.example/a", None, TODAY, fetch=fetch)).outcome == "passed"


async def test_a_slow_page_goes_to_review(monkeypatch):
    monkeypatch.setattr(checks, "TIME_LIMIT", 0.2)

    async def slow(request):
        await asyncio.sleep(2)
        return ok(html(days_ago(1)))
    r = await check("https://news.example/a", {"news.example/a": slow})
    assert r.outcome == "review" and "longer than" in r.reason


# ---------- sites that don't want automated visitors ----------

ROBOTS = "User-agent: *\nDisallow: /private/\n\nUser-agent: source-link-check\nDisallow: /members/\n"


@pytest.mark.parametrize("path, outcome", [("/a", "passed"), ("/members/a", "review"), ("/private/a", "passed")])
async def test_robots_txt_is_obeyed(path, outcome):
    # our own group (source-link-check) applies instead of the * group, as robots.txt rules say
    pages = {"news.example/robots.txt": ok(ROBOTS, ctype="text/plain"), f"news.example{path}": ok(html(days_ago(1)))}
    fetch, seen = network(pages)
    r = await check_source(f"https://news.example{path}", None, TODAY, fetch=fetch)
    assert r.outcome == outcome
    if outcome == "review":
        assert "robots.txt" in r.reason and [q.url.path for q in seen] == ["/robots.txt"]


async def test_a_robots_txt_that_cannot_be_read_means_review():
    pages = {"news.example/robots.txt": ok("down", status=503), "news.example/a": ok(html(days_ago(1)))}
    r = await check("https://news.example/a", pages)
    assert r.outcome == "review" and "could not read" in r.reason


async def test_robots_txt_is_read_once_per_site_per_sweep():
    pages = {"news.example/robots.txt": ok("User-agent: *\nAllow: /\n", ctype="text/plain"),
             "news.example/a": ok(html(days_ago(1))), "news.example/b": ok(html(days_ago(2)))}
    fetch, seen = network(pages)
    cache = {}
    for path in ("/a", "/b"):
        assert (await check_source(f"https://news.example{path}", None, TODAY, robots=cache, fetch=fetch)).outcome == "passed"
    assert [q.url.path for q in seen] == ["/robots.txt", "/a", "/b"]


async def test_a_redirect_to_a_disallowed_page_goes_to_review():
    pages = {"short.example/x": httpx.Response(302, headers={"location": "https://news.example/members/a"}),
             "news.example/robots.txt": ok(ROBOTS, ctype="text/plain")}
    r = await check("https://short.example/x", pages)
    assert r.outcome == "review" and "news.example's robots.txt" in r.reason


@pytest.mark.parametrize("need_date", [True, False])
async def test_fca_pages_are_never_opened(need_date):
    fetch, seen = network({})
    r = await check_source("https://www.fca.org.uk/news/press-releases/x", None, TODAY, need_date=need_date, fetch=fetch)
    assert r.outcome == "review" and "Financial Conduct Authority" in r.reason and seen == []


async def test_a_redirect_to_fca_is_not_followed():
    fetch, seen = network({"short.example/x": httpx.Response(302, headers={"location": "https://www.fca.org.uk/news"})})
    r = await check_source("https://short.example/x", None, TODAY, fetch=fetch)
    assert r.outcome == "review" and "terms do not allow automated access" in r.reason
    assert all(q.headers["host"] == "short.example" for q in seen)


# ---------- the page's date (F4.1b) ----------

@pytest.mark.parametrize("markup, expected", [
    ('<script type="application/ld+json">{"@graph": [{"@type": "WebPage"}, {"datePublished": "2026-12-20T08:00:00Z"}]}'
     '</script><time datetime="2026-01-01">', "2026-12-20"),
    ('<script type="application/ld+json">[{"datePublished": "2026-12-19"}]</script>', "2026-12-19"),
    ('<meta property="og:published_time" content="2026-12-18T23:59:00-05:00">', "2026-12-18"),
    ('<meta name="date" content="2026-12-17">', "2026-12-17"),
    ('<meta itemprop="datePublished" content="2026-12-16">', "2026-12-16"),
    ('<meta name="DC.date.issued" content="Tue, 15 Dec 2026 10:00:00 GMT">', "2026-12-15"),
    ('<p>Posted <time datetime="2026-12-14T10:00">14 Dec</time></p>', "2026-12-14"),
    ('<script type="application/ld+json">{broken</script><meta name="pubdate" content="2026-12-13">', "2026-12-13"),
])
def test_dates_are_read_from_the_usual_places(markup, expected):
    assert page_date(f"<html><head>{markup}</head><body></body></html>") == date.fromisoformat(expected)


@pytest.mark.parametrize("body, expected", [
    ('<p class="article__time">December 21, 2026</p>', "2026-12-21"),          # the Federal Reserve's layout
    ('<div class="pub-date">Published: 21 Dec 2026</div>', "2026-12-21"),
    ('<span id="releaseDate">Release date:<b> 3rd March 2026</b></span>', "2026-03-03"),
    ('<div class="meta-date"><span>Sept. 9, 2026</span></div>', "2026-09-09"),
    ('<div id="lastUpdate" class="lastUpdate">December 1, 2026</div><p class="date">20 Dec 2026</p>', "2026-12-20"),
])
def test_dates_shown_as_text_in_a_date_label(body, expected):
    assert page_date(f"<html><body>{body}</body></html>") == date.fromisoformat(expected)


@pytest.mark.parametrize("body", [
    '<div class="lastUpdate">December 21, 2026</div>',                  # an update date is not a publication date
    '<p class="date">Smarch 21, 2026</p>',                              # not a real month
    '<p class="date">February 30, 2026</p>',                            # not a real day
    '<p>Published December 21, 2026</p>',                               # no date label on the element
    '<div class="article-date">The rule, announced on December 21, 2026, takes effect after a long '
    'consultation that started in the spring.</div>',                   # a paragraph, not a label
])
def test_other_text_is_not_taken_as_the_date(body):
    assert page_date(f"<html><body>{body}</body></html>") is None


def test_a_meta_tag_wins_over_a_text_label():
    page = '<html><head><meta name="date" content="2026-12-10"></head><body><p class="date">December 21, 2026</p>'
    assert page_date(page) == date(2026, 12, 10)


@pytest.mark.parametrize("markup", ['<meta name="date" content="2026-13-45">', '<time datetime="soon">',
                                    '<meta name="description" content="2026-12-20">', ""])
def test_no_real_date_gives_none(markup):
    assert page_date(f"<html><head>{markup}</head></html>") is None


async def test_a_page_with_no_date_goes_to_review():
    r = await check("https://news.example/a", {"news.example/a": ok(html())})
    assert r.outcome == "review" and "no publication date" in r.reason


# ---------- the age limit (F4.1c) ----------

@pytest.mark.parametrize("age, outcome", [(0, "passed"), (13, "passed"), (14, "passed"), (15, "rejected"), (90, "rejected")])
async def test_the_page_date_decides_the_age(age, outcome):
    r = await check("https://news.example/a", {"news.example/a": ok(html(days_ago(age)))})
    assert r.outcome == outcome and r.page_date == days_ago(age)


async def test_an_old_date_from_the_ai_is_rejected_without_opening_the_page():
    async def never(url, **kw):
        raise AssertionError("the page should not be opened")
    r = await check_source("https://news.example/a", days_ago(20), TODAY, fetch=never)
    assert r.outcome == "rejected" and "more than 14 days" in r.reason


async def test_the_page_date_wins_over_the_ai_date():
    r = await check("https://news.example/a", {"news.example/a": ok(html(days_ago(6)))}, ai_date=days_ago(1))
    assert (r.outcome, r.page_date) == ("passed", days_ago(6)) and f"the AI said {days_ago(1)}" in r.reason


async def test_a_page_dated_in_the_future_goes_to_review():
    r = await check("https://news.example/a", {"news.example/a": ok(html((TODAY + timedelta(days=5)).isoformat()))})
    assert r.outcome == "review" and "future" in r.reason


# ---------- status codes and blocked pages (F4.1d) ----------

@pytest.mark.parametrize("status", [404, 410])
async def test_a_page_that_is_gone_is_a_dead_link(status):
    r = await check("https://news.example/a", {"news.example/a": ok("gone", status=status)})
    assert (r.outcome, r.http_status) == ("rejected", status)


@pytest.mark.parametrize("status", [401, 403, 429])
async def test_a_site_that_blocks_the_check_goes_to_review(status):
    r = await check("https://news.example/a", {"news.example/a": ok("no", status=status)})
    assert r.outcome == "review" and "blocks automated checks" in r.reason


async def test_a_challenge_page_goes_to_review():
    challenge = ok("<html><title>Just a moment...</title></html>", status=503)
    r = await check("https://news.example/a", {"news.example/a": challenge})
    assert r.outcome == "review" and "blocks" in r.reason
    flagged = ok(html(days_ago(1)), **{"cf-mitigated": "challenge"})
    assert (await check("https://news.example/a", {"news.example/a": flagged})).outcome == "review"


async def test_a_server_error_goes_to_review():
    r = await check("https://news.example/a", {"news.example/a": ok("oops", status=500)})
    assert r.outcome == "review" and "500" in r.reason


async def test_a_pdf_goes_to_review_but_counts_as_a_live_link():
    pages = {"news.example/a.pdf": ok("%PDF-1.7", ctype="application/pdf")}
    r = await check("https://news.example/a.pdf", pages)
    assert r.outcome == "review" and "application/pdf" in r.reason
    assert (await check("https://news.example/a.pdf", pages, need_date=False)).outcome == "passed"


# ---------- the sweep ----------

@pytest.fixture
def sweep_run(monkeypatch):
    tag = f"checktest{uuid.uuid4().hex[:8]}"
    run_id = f"sweep-{tag}"
    DB.sweeps.insert_one({"id": run_id, "status": "running", "trigger": "manual"})

    def plug(outage_items: list[dict], verdicts: dict[str, SourceResult]):
        async def pretend_ai(prompt: str, session_id: str) -> str:
            category = re.search(r"ONE category only: (\w+)", prompt).group(1)
            return json.dumps(outage_items if category == "outage" else [])

        async def pretend_check(url, ai_date, today, **kw):
            return verdicts[url.rsplit("/", 1)[-1]]
        monkeypatch.setattr(sweep, "_ask_model", pretend_ai)
        monkeypatch.setattr(sweep, "check_source", pretend_check)

    yield tag, run_id, plug
    DB.findings.delete_many({"title": {"$regex": tag}})
    DB.sweeps.delete_many({"id": run_id})


# Stories of their own: test_dedupe runs at the same time on another worker, and the same story would merge.
REMIT = dict(category="outage", companies=["Sample Remit"],
             title="Sample Remit cross-border transfers stuck for a full day",
             summary="Transfers sent through Sample Remit were stuck for a full day after a partner bank failed; "
                     "fees were not refunded.")
REMIT_RETOLD = dict(category="outage", companies=["Sample Remit"],
                    title="Day-long delay: Sample Remit customers report stuck cross-border transfers",
                    summary="Customers of Sample Remit said cross-border transfers were stuck for a day, and fees "
                            "were not refunded.")
OTHER = dict(category="outage", companies=["Other Bank"], title="Other Bank card payments declined across the UK",
             summary="Card payments at Other Bank were declined for most of a morning.")
THIRD = dict(category="outage", companies=["Third Pay"], title="Third Pay merchant settlements delayed by two days",
             summary="Merchants using Third Pay received settlements two days late after a batch failure.")


@SESSION_LOOP
async def test_the_sweep_drops_rejected_items_and_marks_review_items(sweep_run):
    tag, run_id, plug = sweep_run
    plug([_item(tag, REMIT, f"https://one.example/{tag}-pass", "One"),
          _item(tag, OTHER, f"https://two.example/{tag}-review", "Two"),
          _item(tag, THIRD, f"https://three.example/{tag}-dead", "Three")],
         {f"{tag}-pass": SourceResult("passed", "page opened; dated 2026-12-21", 200, "2026-12-21"),
          f"{tag}-review": SourceResult("review", "the site blocks automated checks (403)", 403),
          f"{tag}-dead": SourceResult("rejected", "dead link: the page is gone (404)", 404)})
    await sweep.execute_sweep(run_id)
    saved = {d["source_url"].rsplit("/", 1)[-1]: d for d in DB.findings.find({"sweep_id": run_id}, {"_id": 0})}
    assert set(saved) == {f"{tag}-pass", f"{tag}-review"}
    passed, review = saved[f"{tag}-pass"], saved[f"{tag}-review"]
    assert passed["published_date"] == "2026-12-21" and passed["source_check"]["outcome"] == "passed"
    assert review["status"] == "pending" and review["source_check"]["outcome"] == "review"
    assert review["source_check"]["http_status"] == 403 and "blocks" in review["source_check"]["reason"]
    out = DB.sweeps.find_one({"id": run_id})["categories"]["outage"]
    assert (out["found"], out["added"], out["rejected"], out["skipped"]) == (3, 2, 1, 0)


@SESSION_LOOP
async def test_a_dead_extra_publisher_is_not_merged(sweep_run):
    tag, run_id, plug = sweep_run
    earlier = _store_earlier(tag, REMIT, f"https://news-one.example/{tag}")
    plug([_item(tag, REMIT_RETOLD, f"https://news-two.example/{tag}-dead", "News Two")],
         {f"{tag}-dead": SourceResult("rejected", "dead link: the page is gone (404)", 404)})
    await sweep.execute_sweep(run_id)
    assert DB.findings.find_one({"id": earlier.id})["extra_sources"] == []
    out = DB.sweeps.find_one({"id": run_id})["categories"]["outage"]
    assert (out["merged"], out["skipped"], out["added"]) == (0, 1, 0)


@SESSION_LOOP
async def test_a_check_that_breaks_sends_the_item_to_review(sweep_run, monkeypatch):
    tag, run_id, plug = sweep_run
    plug([_item(tag, REMIT, f"https://one.example/{tag}-x", "One")], {})

    async def broken(url, ai_date, today, **kw):
        raise RuntimeError("bug")
    monkeypatch.setattr(sweep, "check_source", broken)
    await sweep.execute_sweep(run_id)
    doc = DB.findings.find_one({"sweep_id": run_id})
    assert doc["source_check"]["outcome"] == "review" and "failed to run" in doc["source_check"]["reason"]


def test_public_routes_hide_the_source_check():
    tag = f"checktest{uuid.uuid4().hex[:8]}"
    f = Finding(**sweep._clean_item(_item(tag, REMIT, f"https://one.example/{tag}", "One")), is_demo=True,
                status="published", published_at=utcnow(), source_check={"outcome": "review", "reason": "the site blocks automated checks (403)"})
    DB.findings.insert_one(f.model_dump())
    try:
        with httpx.Client(base_url=API_URL, timeout=30) as c:
            body = c.get(f"/demo/findings/{f.id}").json()
        assert body["id"] == f.id and "source_check" not in body
    finally:
        DB.findings.delete_many({"id": f.id})
