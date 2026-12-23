"""Duplicate removal (F3.4): a comparison key for links, and a free same-story check by shared wording.

No AI call is made (your choice in F3.4): two findings are the same story when they are in the same category,
found within STORY_WINDOW of each other, and share enough words, or a company and some words. It catches most
retellings; one that shares almost no words can slip through. Tune the constants below if needed."""

import re
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit

from lib.sources import OFFICIAL_SOURCES

STORY_WINDOW = timedelta(days=14)
TITLE_ALONE = 0.8          # share of the shorter title's words in common, enough on its own
TITLE_WITH_COMPANY = 0.5   # ... enough when a company or regulator is shared
TEXT_WITH_COMPANY = 0.3    # Jaccard of title + summary words, enough when a company is shared
MAX_EXTRA_SOURCES = 5

TRACKING = {"fbclid", "gclid", "dclid", "msclkid", "mc_cid", "mc_eid", "igshid", "ref", "ref_src", "cmpid",
            "ocid", "_ga"}
STOPWORDS = set("""a an the and or but of to in on at for from by with as is are was were be been being it its this
that these those after before over under into about amid against than then there their they them new says said
will would can could may might has have had not no more most out up down off all any some per via""".split())


def clean_url(url: object) -> str:
    """A key for comparing links: host without www. or a default port, http and https alike, no #fragment,
    no trailing slash, tracking codes removed and the other query codes sorted. "" when it isn't a web link."""
    if not isinstance(url, str):
        return ""
    try:
        parts = urlsplit(url.strip())
        host = (parts.hostname or "").rstrip(".").lower()
        port = parts.port
    except ValueError:
        return ""
    if parts.scheme.lower() not in ("http", "https") or not host:
        return ""
    if host.startswith("www."):
        host = host[4:]
    if port and port not in (80, 443):
        host = f"{host}:{port}"
    path = re.sub(r"/+$", "", parts.path)
    query = sorted((k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
                   if not k.lower().startswith("utm_") and k.lower() not in TRACKING)
    return host + path + (f"?{urlencode(query)}" if query else "")


def site_of(url: object) -> str:
    """The website part of a link's key, e.g. 'example.com'."""
    return clean_url(url).split("/", 1)[0].split("?", 1)[0]


def _singular(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def words(text: object) -> set[str]:
    """Key words: lower-cased, filler words and very short words dropped, simple plurals made singular."""
    if not isinstance(text, str):
        return set()
    return {_singular(w) for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2 and w not in STOPWORDS}


_ALIASES = {n.casefold(): s.name.casefold() for s in OFFICIAL_SOURCES for n in s.names}


def companies_of(story: dict) -> set[str]:
    """Company and regulator names, case-folded; a regulator's short and long names count as one."""
    out = set()
    for c in story.get("companies") or []:
        if isinstance(c, str) and c.strip():
            name = c.strip().casefold()
            out.add(_ALIASES.get(name, name))
    return out


def _aware(value: object) -> datetime | None:
    if not isinstance(value, datetime):
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def same_story(a: dict, b: dict) -> bool:
    """Whether two findings (as dicts with category, title, summary, companies and found_at) tell the same story."""
    if a.get("category") != b.get("category"):
        return False
    found_a, found_b = _aware(a.get("found_at")), _aware(b.get("found_at"))
    if found_a and found_b and abs(found_a - found_b) > STORY_WINDOW:
        return False
    title_a, title_b = words(a.get("title")), words(b.get("title"))
    if not title_a or not title_b:
        return False
    title_share = len(title_a & title_b) / min(len(title_a), len(title_b))
    if title_share >= TITLE_ALONE:
        return True
    if not companies_of(a) & companies_of(b):
        return False
    if title_share >= TITLE_WITH_COMPANY:
        return True
    text_a = title_a | words(a.get("summary"))
    text_b = title_b | words(b.get("summary"))
    return len(text_a & text_b) / len(text_a | text_b) >= TEXT_WITH_COMPANY
