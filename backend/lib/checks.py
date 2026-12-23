"""Quality checks a finding passes before it can be published (F4).

F4.1, the source page: open the finding's link safely, confirm when the page was published, and decide:
- passed:   the page opens, has a date and is at most MAX_AGE_DAYS old;
- review:   it may be fine, but an editor should look (blocked by the site, no clear date, not a web page...);
- rejected: the link is dead, points into a private network, or the story is too old. Not saved at all.

Sites that don't want automated visitors are left alone: a listed body whose terms forbid bots (FCA, see
lib/sources.py) is never opened, and every site's robots.txt is obeyed. Those items go to review instead.
"""

import asyncio
import ipaddress
import json
import re
import socket
from dataclasses import dataclass, field
from datetime import date, timedelta
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from typing import Literal, Optional
from functools import partial
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser

import httpx

from lib.sources import no_automated_access

MAX_AGE_DAYS = 14        # older than this is rejected (F4.1c)
FUTURE_SLACK_DAYS = 2    # a page dated further ahead than this goes to review (time zones allow a little)
DATE_SLACK_DAYS = 2      # the AI's date may differ from the page's by this much without a note
TIME_LIMIT = 8.0         # seconds for the whole page, redirects included
MAX_BYTES = 1_000_000    # read at most this much of a page; dates sit near the top
MAX_REDIRECTS = 5
PORTS = {None, 80, 443}
ROBOTS_AGENT = "source-link-check"  # the name robots.txt rules are matched against
USER_AGENT = f"Mozilla/5.0 (compatible; {ROBOTS_AGENT}/1.0)"
HTML_TYPES = ("text/html", "application/xhtml+xml")
REDIRECTS = {301, 302, 303, 307, 308}
GONE = {404, 410}
BLOCKED = {401, 403, 429}
CHALLENGE_TEXT = ("just a moment...", "checking your browser", "enable javascript and cookies to continue",
                  "attention required! | cloudflare", "verify you are human")
META_DATES = ("article:published_time", "og:published_time", "datepublished", "pubdate", "publishdate",
              "date", "dc.date", "dc.date.issued", "dcterms.issued", "dcterms.created")


class Refused(Exception):
    """A link the checker will not open: not http(s), another port, or an address in a private network."""


class Dead(Exception):
    """The site's host name does not exist."""


class TooManyRedirects(Exception):
    pass


class NotAllowed(Exception):
    """The site does not want automated visitors: its terms (a listed body) or its robots.txt say so."""


@dataclass
class Page:
    status: int
    url: str  # the final address, after redirects
    content_type: str
    text: str
    headers: dict = field(default_factory=dict)


@dataclass
class SourceResult:
    outcome: Literal["passed", "review", "rejected"]
    reason: str
    http_status: Optional[int] = None
    page_date: Optional[str] = None
    final_url: Optional[str] = None


# ---------- opening a page safely (F4.1a) ----------

def unsafe_address(addr: str) -> bool:
    """True for any address that is not on the public internet: private, loopback, link-local (which includes
    the cloud metadata address 169.254.169.254), shared, reserved, unspecified or multicast; IPv4 written inside
    IPv6 is unwrapped first."""
    try:
        ip = ipaddress.ip_address(addr.split("%", 1)[0])
    except ValueError:
        return True
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return not ip.is_global or ip.is_multicast


async def resolve(host: str) -> list[str]:
    """Every address a host name points to. A name that does not exist raises Dead."""
    try:
        infos = await asyncio.to_thread(socket.getaddrinfo, host, None, 0, socket.SOCK_STREAM)
    except socket.gaierror as exc:
        if exc.errno in {socket.EAI_NONAME, getattr(socket, "EAI_NODATA", socket.EAI_NONAME)}:
            raise Dead(f"{host} does not exist") from exc
        raise
    return list(dict.fromkeys(info[4][0] for info in infos))


async def _robots_allow(url: str, cache: dict, fetcher) -> None:
    """Raise NotAllowed unless the site's robots.txt lets ROBOTS_AGENT open this page. One read per site per
    sweep (cache). As RFC 9309 says: no robots.txt (4xx) allows everything; one that can't be read (5xx, no
    answer) allows nothing."""
    parts = urlsplit(url)
    origin = f"{parts.scheme}://{parts.netloc}".lower()
    if origin not in cache:
        try:
            page = await fetcher(origin + "/robots.txt")
        except (TooManyRedirects, TimeoutError, httpx.HTTPError, OSError):
            page = None
        if page is None or page.status >= 500:
            cache[origin] = None
        else:
            rules = RobotFileParser()
            if page.status >= 400:
                rules.allow_all = True
            else:
                rules.parse(page.text.splitlines())
            cache[origin] = rules
    rules = cache[origin]
    if rules is None:
        raise NotAllowed(f"could not read {parts.hostname}'s robots.txt; open the link by hand")
    if not rules.can_fetch(ROBOTS_AGENT, url):
        raise NotAllowed(f"{parts.hostname}'s robots.txt asks automated checkers not to open this page; "
                         "open the link by hand")


async def fetch_page(url: str, *, resolver=resolve, transport: httpx.AsyncBaseTransport | None = None,
                     robots: dict | None = None) -> Page:
    """Open a page the safe way. Each hop's host is looked up and every address it gives is checked before
    anything is sent; the request then goes to that checked address (the real host name still goes in the
    Host header and the certificate check), so the name cannot be switched to a private address in between.
    Redirects are followed by hand so each one is checked too. Reads at most MAX_BYTES.
    With robots (a per-sweep cache), each hop must also be allowed: never a listed body whose terms forbid
    bots, and only what the site's robots.txt permits."""
    async with asyncio.timeout(TIME_LIMIT):
        async with httpx.AsyncClient(transport=transport, follow_redirects=False, timeout=TIME_LIMIT) as client:
            for _ in range(MAX_REDIRECTS + 1):
                parts = urlsplit(url)
                try:
                    port = parts.port
                except ValueError as exc:
                    raise Refused("the link has a broken port number") from exc
                host = parts.hostname
                if parts.scheme not in ("http", "https") or not host or parts.username or port not in PORTS:
                    raise Refused("only plain http(s) links on the usual ports are opened")
                if robots is not None and (body := no_automated_access(url)):
                    raise NotAllowed(f"{body.name}'s terms do not allow automated access; open the link by hand")
                addrs = await resolver(host)
                if not addrs:
                    raise Dead(f"{host} does not exist")
                if any(unsafe_address(a) for a in addrs):
                    raise Refused(f"{host} points to a private network address")
                if robots is not None:
                    await _robots_allow(url, robots, partial(fetch_page, resolver=resolver, transport=transport))
                ip = addrs[0]
                netloc = (f"[{ip}]" if ":" in ip else ip) + (f":{port}" if port else "")
                target = urlunsplit((parts.scheme, netloc, parts.path or "/", parts.query, ""))
                headers = {"Host": host + (f":{port}" if port else ""), "User-Agent": USER_AGENT,
                           "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.5"}
                is_name = not _is_ip(host)
                ext = {"sni_hostname": host} if parts.scheme == "https" and is_name else {}
                resp = await client.send(client.build_request("GET", target, headers=headers, extensions=ext),
                                         stream=True)
                try:
                    if resp.status_code in REDIRECTS and resp.headers.get("location"):
                        url = urljoin(url, resp.headers["location"])
                        continue
                    body = bytearray()
                    async for chunk in resp.aiter_bytes():
                        body += chunk
                        if len(body) >= MAX_BYTES:
                            break
                    charset = resp.charset_encoding or "utf-8"
                    try:
                        text = bytes(body[:MAX_BYTES]).decode(charset, errors="replace")
                    except LookupError:
                        text = bytes(body[:MAX_BYTES]).decode("utf-8", errors="replace")
                    return Page(resp.status_code, url, resp.headers.get("content-type", ""), text,
                                {k.lower(): v for k, v in resp.headers.items()})
                finally:
                    await resp.aclose()
            raise TooManyRedirects(f"more than {MAX_REDIRECTS} redirects")


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


# ---------- the page's date (F4.1b) ----------

MONTHS = {m: i for i, names in enumerate(
    [("january", "jan"), ("february", "feb"), ("march", "mar"), ("april", "apr"), ("may",), ("june", "jun"),
     ("july", "jul"), ("august", "aug"), ("september", "sep", "sept"), ("october", "oct"), ("november", "nov"),
     ("december", "dec")], start=1) for m in names}
LABEL_HINT = re.compile(r"date|time|publish|posted|released", re.I)
LABEL_NOT = re.compile(r"updat|modif|revis", re.I)  # a "last updated" date is not the publication date
_MONTH = r"([A-Za-z]{3,9})\.?"
WRITTEN = (re.compile(rf"{_MONTH}\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})"),   # December 21, 2026
           re.compile(rf"(\d{{1,2}})(?:st|nd|rd|th)?\s+{_MONTH},?\s+(\d{{4}})"))   # 21 December 2026
LABEL_TEXT_MAX = 60  # a date label is short; longer text is a paragraph that merely mentions a date


def written_date(text: str) -> Optional[date]:
    """A date written out in words, as the whole of a short label: 'December 21, 2026', 'Published: 21 Dec
    2026'. A month name must be real; the text may carry a short prefix such as 'Release Date:'."""
    text = " ".join(text.split())
    if not text or len(text) > LABEL_TEXT_MAX:
        return None
    for i, pattern in enumerate(WRITTEN):
        m = pattern.search(text)
        if not m:
            continue
        month_name, day, year = (m[1], m[2], m[3]) if i == 0 else (m[2], m[1], m[3])
        month = MONTHS.get(month_name.lower())
        if month:
            try:
                return date(int(year), month, int(day))
            except ValueError:
                return None
    return as_date(text)


class _DateFinder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.json_ld: list[str] = []
        self.meta: dict[str, str] = {}
        self.time: Optional[str] = None
        self.labels: list[str] = []  # text of elements whose class or id says date/time/published
        self._in_ld = False
        self._buf: list[str] = []
        self._label: Optional[list] = None  # [tag, depth, parts] while inside a date label

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if self._label is not None and tag == self._label[0]:
            self._label[1] += 1
        elif self._label is None and len(self.labels) < 5 and tag not in ("script", "style", "meta", "time"):
            names = f"{a.get('class', '')} {a.get('id', '')}"
            if LABEL_HINT.search(names) and not LABEL_NOT.search(names):
                self._label = [tag, 1, []]
        if tag == "script" and a.get("type", "").strip().lower() == "application/ld+json":
            self._in_ld, self._buf = True, []
        elif tag == "meta":
            name = (a.get("property") or a.get("name") or a.get("itemprop") or "").strip().lower()
            if name and a.get("content") and name not in self.meta:
                self.meta[name] = a["content"]
        elif tag == "time" and self.time is None and a.get("datetime"):
            self.time = a["datetime"]

    def handle_data(self, data):
        if self._in_ld:
            self._buf.append(data)
        if self._label is not None:
            self._label[2].append(data)

    def handle_endtag(self, tag):
        if self._label is not None and tag == self._label[0]:
            self._label[1] -= 1
            if self._label[1] == 0:
                self.labels.append("".join(self._label[2]))
                self._label = None
        if tag == "script" and self._in_ld:
            self._in_ld = False
            self.json_ld.append("".join(self._buf))


def as_date(value) -> Optional[date]:
    """A real calendar date from '2026-12-20', '2026-12-20T09:30:00+05:30' or 'Sun, 20 Dec 2026 09:30:00 GMT'."""
    if not isinstance(value, str) or not value.strip():
        return None
    m = re.match(r"\s*(\d{4})-(\d{2})-(\d{2})", value)
    if m:
        try:
            return date(int(m[1]), int(m[2]), int(m[3]))
        except ValueError:
            return None
    try:
        return parsedate_to_datetime(value).date()
    except (TypeError, ValueError, IndexError):
        return None


def _date_published(node) -> Optional[str]:
    if isinstance(node, dict):
        if isinstance(node.get("datePublished"), str):
            return node["datePublished"]
        children = node.values()
    elif isinstance(node, list):
        children = node
    else:
        return None
    for child in children:
        found = _date_published(child)
        if found:
            return found
    return None


def page_date(html: str) -> Optional[date]:
    """When the page says it was published: JSON-LD datePublished, then the usual meta tags, then the first
    <time datetime>, then a short label whose class or id says date/time/published (many regulators show the
    date only as text, such as <p class="article__time">December 21, 2026</p>). None when there is no date."""
    finder = _DateFinder()
    try:
        finder.feed(html)
        finder.close()
    except Exception:  # noqa: BLE001 - a broken page just means no date
        pass
    for block in finder.json_ld:
        try:
            found = as_date(_date_published(json.loads(block)))
        except ValueError:
            continue
        if found:
            return found
    for name in META_DATES:
        found = as_date(finder.meta.get(name))
        if found:
            return found
    found = as_date(finder.time)
    if found:
        return found
    for text in finder.labels:
        found = written_date(text)
        if found:
            return found
    return None


# ---------- the decision (F4.1b-d) ----------

def _blocked(page: Page) -> bool:
    if page.status in BLOCKED or "challenge" in page.headers.get("cf-mitigated", ""):
        return True
    head = page.text[:5000].lower()
    return page.status >= 400 and any(t in head for t in CHALLENGE_TEXT)


async def check_source(url: str, ai_date: Optional[str], today: date, *, need_date: bool = True,
                       robots: dict | None = None, fetch=fetch_page) -> SourceResult:
    """Open a finding's source page and decide passed, review or rejected (table in the module docstring).
    With need_date=False only the link is checked, for an extra publisher of a story already on the board.
    robots: robots.txt rules already read during this sweep, by site; a new dict when not given."""
    oldest = today - timedelta(days=MAX_AGE_DAYS)
    ai = as_date(ai_date)
    if need_date and ai and ai < oldest:
        return SourceResult("rejected", f"published {ai}, more than {MAX_AGE_DAYS} days ago")
    try:
        page = await fetch(url, robots={} if robots is None else robots)
    except NotAllowed as exc:
        return SourceResult("review", str(exc))
    except Refused as exc:
        return SourceResult("rejected", str(exc))
    except Dead as exc:
        return SourceResult("rejected", f"dead link: {exc}")
    except TooManyRedirects as exc:
        return SourceResult("review", str(exc))
    except (TimeoutError, httpx.TimeoutException):
        return SourceResult("review", f"the page took longer than {TIME_LIMIT:g} seconds to open")
    except (httpx.HTTPError, OSError) as exc:
        return SourceResult("review", f"could not open the page ({type(exc).__name__})")

    def result(outcome, reason, found: Optional[date] = None) -> SourceResult:
        return SourceResult(outcome, reason, page.status, found.isoformat() if found else None, page.url)

    if page.status in GONE:
        return result("rejected", f"dead link: the page is gone ({page.status})")
    if _blocked(page):
        return result("review", f"the site blocks automated checks ({page.status}); open the link by hand")
    if page.status >= 400:
        return result("review", f"the site answered {page.status}")
    if not need_date:
        return result("passed", "page opened")
    if page.content_type.split(";")[0].strip().lower() not in HTML_TYPES:
        kind = page.content_type.split(";")[0].strip() or "unknown"
        return result("review", f"not a web page ({kind}); check the date by hand")
    found = page_date(page.text)
    if found is None:
        return result("review", "no publication date found on the page")
    if found < oldest:
        return result("rejected", f"the page is dated {found}, more than {MAX_AGE_DAYS} days ago", found)
    if found > today + timedelta(days=FUTURE_SLACK_DAYS):
        return result("review", f"the page is dated {found}, in the future", found)
    reason = f"page opened; dated {found}"
    if ai and abs((found - ai).days) > DATE_SLACK_DAYS:
        reason += f" (the AI said {ai})"
    return result("passed", reason, found)
