"""Share previews for finding pages (F6.3d).

Link previews (WhatsApp, LinkedIn, Slack, X) read the HTML the server sends and never run the app's JavaScript,
so for /finding/<id> and /demo/finding/<id> the server writes that finding's title and summary into the page's
<title>, description and Open Graph tags. Every other page keeps the site-wide text from index.html."""

import html
import re

SITE_NAME = "Fintech Problem Radar"
DESCRIPTION_MAX = 200
FINDING_PATH = re.compile(r"^(demo/)?finding/([A-Za-z0-9-]{1,64})/?$")
_TITLE = re.compile(r"<title>.*?</title>", re.S)
_DESCRIPTION = re.compile(r'<meta\s+name="description"[^>]*>', re.S)
_SOCIAL = re.compile(r'\s*<meta\s+(?:property="og:[^"]*"|name="twitter:[^"]*")[^>]*>', re.S)


def finding_path(path: str) -> tuple[bool, str] | None:
    """(is_demo, finding id) when the path is a finding page, otherwise None."""
    m = FINDING_PATH.match(path)
    return (bool(m.group(1)), m.group(2)) if m else None


def _short(text: str, limit: int = DESCRIPTION_MAX) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rsplit(" ", 1)[0] + "…"


def preview_tags(title: str, description: str, url: str, kind: str = "website") -> str:
    e = lambda s: html.escape(s, quote=True)  # noqa: E731 - every value is escaped before it goes into the page
    return "\n".join([
        f'    <meta property="og:site_name" content="{e(SITE_NAME)}" />',
        f'    <meta property="og:type" content="{kind}" />',
        f'    <meta property="og:title" content="{e(title)}" />',
        f'    <meta property="og:description" content="{e(description)}" />',
        *([f'    <meta property="og:url" content="{e(url)}" />'] if url else []),
        '    <meta name="twitter:card" content="summary" />',
        f'    <meta name="twitter:title" content="{e(title)}" />',
        f'    <meta name="twitter:description" content="{e(description)}" />',
    ])


def finding_page(base_html: str, finding: dict, url: str, *, show_summary: bool = True) -> str:
    """index.html with the finding's own title, description and preview tags. With show_summary False (the Pro gate
    is on and this is a live finding) the preview gives the headline only, not the content behind the gate."""
    title = f"{finding['title']} — {SITE_NAME}"
    sample = "Sample finding (example data). " if finding.get("is_demo") else ""
    description = _short(sample + (finding.get("summary") or "") if show_summary
                         else f"A fintech problem found by {SITE_NAME}. AI-gathered; check the source.")
    page = _TITLE.sub(lambda _: f"<title>{html.escape(title)}</title>", base_html, count=1)
    page = _DESCRIPTION.sub(lambda _: f'<meta name="description" content="{html.escape(description, quote=True)}" />',
                            page, count=1)
    page = _SOCIAL.sub("", page)
    return page.replace("</head>", preview_tags(finding["title"], description, url, "article") + "\n  </head>", 1)
