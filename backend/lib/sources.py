"""Official sources (F3.3): the regulators and official bodies a regulation finding may link to.

Taken from docs/official-sources.md, which records what each body's own site says (checked 2026-12-24);
keep the two in step. linking = "permission_needed" means the body's policy asks for permission before
other sites link to its inner pages (RBI, MAS): until it is given, findings about that body link to a news
report instead and count as "reported". Change it to "allowed" once permission arrives
(docs/link-permission-requests.md).

automated = "not_allowed" means the body's terms forbid bots without written consent (FCA): the source page
check (F4.1) never opens its pages, and its findings go to an editor to open by hand."""

from dataclasses import dataclass
from typing import Literal
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Source:
    name: str
    market: str  # India, US, UK, EU, Singapore or Global
    domains: tuple[str, ...]  # a link on one of these hosts, or a subdomain of one, counts
    home: str
    names: tuple[str, ...]  # how findings may name the body in `companies`
    linking: Literal["allowed", "permission_needed"] = "allowed"
    automated: Literal["allowed", "not_allowed"] = "allowed"


OFFICIAL_SOURCES: tuple[Source, ...] = (
    Source("Reserve Bank of India", "India", ("rbi.org.in",), "https://www.rbi.org.in/",
           ("Reserve Bank of India", "RBI"), linking="permission_needed"),
    Source("Securities and Exchange Board of India", "India", ("sebi.gov.in",), "https://www.sebi.gov.in/",
           ("Securities and Exchange Board of India", "SEBI")),
    Source("National Payments Corporation of India", "India", ("npci.org.in",), "https://www.npci.org.in/",
           ("National Payments Corporation of India", "NPCI"), linking="permission_needed"),
    Source("Federal Reserve Board", "US", ("federalreserve.gov",), "https://www.federalreserve.gov/",
           ("Federal Reserve", "Federal Reserve Board", "Fed")),
    Source("Office of the Comptroller of the Currency", "US", ("occ.gov",), "https://www.occ.gov/",
           ("Office of the Comptroller of the Currency", "OCC")),
    Source("Consumer Financial Protection Bureau", "US", ("consumerfinance.gov",), "https://www.consumerfinance.gov/",
           ("Consumer Financial Protection Bureau", "CFPB")),
    Source("Financial Conduct Authority", "UK", ("fca.org.uk",), "https://www.fca.org.uk/",
           ("Financial Conduct Authority", "FCA"), automated="not_allowed"),
    Source("Payment Systems Regulator", "UK", ("psr.org.uk",), "https://www.psr.org.uk/",
           ("Payment Systems Regulator", "PSR")),
    Source("Bank of England", "UK", ("bankofengland.co.uk", "prarulebook.co.uk"), "https://www.bankofengland.co.uk/",
           ("Bank of England", "Prudential Regulation Authority", "PRA")),
    Source("European Banking Authority", "EU", ("eba.europa.eu",), "https://www.eba.europa.eu/",
           ("European Banking Authority", "EBA")),
    Source("European Central Bank", "EU", ("ecb.europa.eu", "bankingsupervision.europa.eu"), "https://www.ecb.europa.eu/",
           ("European Central Bank", "ECB")),
    Source("European Commission", "EU", ("commission.europa.eu", "ec.europa.eu"), "https://commission.europa.eu/",
           ("European Commission",)),
    Source("European Securities and Markets Authority", "EU", ("esma.europa.eu",), "https://www.esma.europa.eu/",
           ("European Securities and Markets Authority", "ESMA")),
    Source("Monetary Authority of Singapore", "Singapore", ("mas.gov.sg",), "https://www.mas.gov.sg/",
           ("Monetary Authority of Singapore", "MAS"), linking="permission_needed"),
    Source("Financial Action Task Force", "Global", ("fatf-gafi.org",), "https://www.fatf-gafi.org/",
           ("Financial Action Task Force", "FATF")),
)

PROMPT_MARKETS = ("India", "US", "UK", "EU", "Singapore", "Global")


def source_for(url: object) -> Source | None:
    """The listed body whose site the link is on: matched on the link's host only (not its path or query),
    which must be a listed domain or a subdomain of one. Only http(s) links count."""
    if not isinstance(url, str):
        return None
    try:
        parts = urlsplit(url.strip())
        host = (parts.hostname or "").rstrip(".").lower()
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not host:
        return None
    for source in OFFICIAL_SOURCES:
        if any(host == d or host.endswith("." + d) for d in source.domains):
            return source
    return None


def is_official(url: object) -> bool:
    """True when a regulation finding may link to this page: a listed site whose linking is allowed."""
    source = source_for(url)
    return source is not None and source.linking == "allowed"


def pending_source_named(companies: list[str]) -> Source | None:
    """A listed body awaiting link permission that the finding names in `companies`, if any."""
    named = {c.strip().casefold() for c in companies if isinstance(c, str)}
    for source in OFFICIAL_SOURCES:
        if source.linking == "permission_needed" and named & {n.casefold() for n in source.names}:
            return source
    return None


def sources_for_prompt() -> str:
    """The list for the AI, grouped by market."""
    lines = ["Official sources by market:"]
    for market in PROMPT_MARKETS:
        entries = []
        for s in OFFICIAL_SOURCES:
            if s.market == market:
                sites = ", ".join(s.domains)
                note = "; do NOT link this site yet" if s.linking == "permission_needed" else ""
                entries.append(f"{s.name} ({sites}{note})")
        lines.append(f"- {market}: " + "; ".join(entries))
    return "\n".join(lines)


def no_automated_access(url) -> Source | None:
    """The listed body whose terms forbid automated access to this link's site, or None."""
    src = source_for(url)
    return src if src and src.automated == "not_allowed" else None
