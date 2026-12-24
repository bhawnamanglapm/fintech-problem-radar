"""PRD drafts (F14): a finding turned into a starting product requirements document, in Markdown.

The draft is built only from the finding's saved fields and its "Seen before" findings (F13). No AI call is made
and nothing new is looked up, so it adds no facts. Three kinds of line, each marked (the template is described in
docs/prd-template.md):

    facts        the fields the claim check compares with the source page (F4.2): title, summary, impact, who is
                 affected, companies, dates. Each links to the source.
    Assumption   what the AI model suggested and nobody checked: the product idea, who might pay, existing solutions
    To check     questions the template asks for every finding of its kind; they are prompts, not findings

Everything copied from a finding is escaped, so text from a web page can't add links, images or HTML to the
document."""
import re
from datetime import date

from models.schemas import FindingPublic, PrdDraft, SeenBefore

SECTIONS = ("Problem", "Evidence", "Users", "Existing solutions", "Idea", "Risks", "Open questions")

CATEGORY_LABELS = {"customer_pain": "Customer pain", "regulation": "Regulation",
                   "outage": "Outages & app failures", "industry": "Industry"}
SEVERITY_LABELS = {5: "Critical", 4: "High", 3: "Medium", 2: "Low", 1: "Minor"}
CONFIDENCE_LABELS = {"official": "Official source (a regulator, court or the company itself)",
                     "reported": "Reported (a news or trade publication)",
                     "user_complaint": "User complaints (not confirmed by the company)"}
KEY_DATE_LABELS = {"takes_effect": "Takes effect", "comments_close": "Comments close", "other": "Key date"}

# Risks the template raises for each kind of finding. Questions, so they state nothing about the finding itself.
CATEGORY_RISKS = {
    "customer_pain": "Is this a common problem, or a few loud cases?",
    "regulation": "Could the rule, its dates or who it covers change before it takes effect?",
    "outage": "Will the companies named fix this themselves before a product could reach the market?",
    "industry": "Will the companies affected still be able to buy after this change?",
}
ASSUMPTION = "**Assumption:**"
TO_CHECK = "**To check:**"

_SPECIAL = re.compile(r"([\\`*_\[\]<>|{}!~])")
_LINE_START = re.compile(r"^(\s*)([#>+=-]|\d+[.)])")
_URL = re.compile(r"^https?://[^\s<>\"'`\\]+$", re.IGNORECASE)
_RADAR_PATH = re.compile(r"^/[A-Za-z0-9/_-]+$")


def text(value: object) -> str:
    """Finding text made safe inside Markdown: one line, and no character that would start a link, image, HTML,
    code, emphasis, a table cell or a heading."""
    one_line = " ".join(str(value or "").split())
    return _LINE_START.sub(lambda m: f"{m.group(1)}\\{m.group(2)}", _SPECIAL.sub(r"\\\1", one_line))


def url(value: object) -> str | None:
    """A web address safe to use as a Markdown link target, or None: http(s) only, and the brackets that would end
    the link are percent-encoded."""
    u = str(value or "").strip()
    if not _URL.match(u):
        return None
    return u.replace("(", "%28").replace(")", "%29")


def link(label: object, address: object) -> str:
    u = url(address)
    return f"[{text(label) or 'link'}]({u})" if u else text(label)


def radar_link(label: object, site: str, path: str) -> str:
    """A link to a page on the radar itself. Without APP_URL (local development) it stays a path."""
    if site:
        return link(label, f"{site.rstrip('/')}{path}")
    return f"[{text(label) or 'link'}]({path})" if _RADAR_PATH.match(path) else text(label)


def _sourced(value: str, src: str | None) -> str:
    return f"{value} ([source]({src}))" if src else value


def _slug(value: str) -> str:
    words = re.findall(r"[a-z0-9]+", value.lower())
    return "-".join(words)[:60].strip("-") or "finding"


def finding_path(finding_id: str, is_demo: bool) -> str:
    return f"/{'demo/finding' if is_demo else 'finding'}/{finding_id}"


def build(finding: FindingPublic, seen: SeenBefore, site: str, today: date) -> PrdDraft:
    """The PRD draft for one published finding. site is the radar's address (APP_URL), used for links back to the
    finding and to related findings; when empty, those links are left as paths."""
    f = finding
    src = url(f.source_url)
    source_name = f.source_name or "the source"
    idea = f.product_idea or f.title
    out: list[str] = []
    add = out.append

    add(f"# PRD draft: {text(idea)}")
    add("")
    add(f"> Made by Fintech Problem Radar on {today.isoformat()} from one finding: "
        f"{radar_link(f.title, site, finding_path(f.id, f.is_demo))}.")
    add("> It uses only what the finding records. Lines that link to the source come from it; "
        "lines marked **Assumption** are AI suggestions nobody has checked; "
        "lines marked **To check** are questions to answer before you rely on this draft.")
    if f.is_demo:
        add("> This finding is a made-up sample from the demo board, not a real event.")
    add("")
    add("| | |")
    add("| --- | --- |")
    add(f"| Finding | {text(f.title)} |")
    add(f"| Category | {CATEGORY_LABELS.get(f.category, text(f.category))} |")
    add(f"| Market | {text(f.market) if f.market else 'Not recorded'} |")
    add(f"| Severity | {f.severity} of 5 ({SEVERITY_LABELS.get(f.severity, '')}), the AI model's rating |")
    if f.confidence:
        add(f"| Source type | {CONFIDENCE_LABELS[f.confidence]} |")
    published = f" (published {f.published_date})" if f.published_date else ""
    add(f"| Source | {link(source_name, f.source_url)}{published} |")
    add("")

    # 1. Problem
    add(f"## 1. {SECTIONS[0]}")
    add("")
    add(_sourced(text(f.summary), src))
    add("")
    if f.impact:
        add(f"- Impact: {_sourced(text(f.impact), src)}")
    if f.key_date and f.key_date_label:
        add(f"- {KEY_DATE_LABELS[f.key_date_label]}: {f.key_date} ([source]({src}))" if src
            else f"- {KEY_DATE_LABELS[f.key_date_label]}: {f.key_date}")
    if f.correction_note:
        when = f" on {f.corrected_at.date().isoformat()}" if f.corrected_at else ""
        add(f"- Corrected by the radar's editors{when}: {text(f.correction_note)}")
    if f.impact or f.key_date or f.correction_note:
        add("")

    # 2. Evidence
    add(f"## 2. {SECTIONS[1]}")
    add("")
    add(f"- Source: {link(source_name, f.source_url)}{published}"
        + (f", {CONFIDENCE_LABELS[f.confidence].split(' (')[0].lower()}" if f.confidence else ""))
    for extra in f.extra_sources:
        add(f"- Also covered by: {link(extra.name or extra.url, extra.url)}")
    if f.companies:
        add(f"- Companies named: {_sourced(', '.join(text(c) for c in f.companies), src)}")
    if seen.problem:
        markets = ", ".join(seen.markets) if seen.markets else "no market recorded"
        add(f"- Seen before: the radar links {seen.total} published findings to the problem "
            f"\"{text(seen.problem)}\", across {markets}:")
        for r in [*seen.earlier, *seen.later]:
            when = r.published_date or r.found_at.date().isoformat()
            add(f"  - {radar_link(r.title, site, finding_path(r.id, f.is_demo))} ({text(r.market) if r.market else 'market not recorded'}, {when})")
    add(f"- {TO_CHECK} How many customers does this affect, and how often? The finding does not measure it.")
    add("")

    # 3. Users
    add(f"## 3. {SECTIONS[2]}")
    add("")
    if f.who_affected:
        add(f"- Who is affected: {_sourced(text(f.who_affected), src)}")
    else:
        add(f"- {TO_CHECK} Who is affected? The finding does not say.")
    if f.buyer:
        add(f"- Who might pay: {text(f.buyer)}. {ASSUMPTION} Suggested by the AI model, not taken from the source.")
    else:
        add(f"- {TO_CHECK} Who would pay for a fix?")
    add(f"- {TO_CHECK} Talk to people in each group before you settle on one.")
    add("")

    # 4. Existing solutions
    add(f"## 4. {SECTIONS[3]}")
    add("")
    if f.existing_solutions:
        add(f"{ASSUMPTION} The AI model suggested these; nobody has checked that they solve this problem.")
        add("")
        for s in f.existing_solutions:
            add(f"- {link(s.name or s.url, s.url)}")
        add("")
        add(f"- {TO_CHECK} What does each of these not do for the users above?")
    else:
        add(f"- None recorded. {TO_CHECK} Look for existing products before you build.")
    add("")

    # 5. Idea
    add(f"## 5. {SECTIONS[4]}")
    add("")
    add(f"**{text(idea)}**")
    add("")
    if f.product_idea_detail:
        add(text(f.product_idea_detail))
        add("")
    add(f"{ASSUMPTION} The idea is the AI model's suggestion, not research.")
    add("")

    # 6. Risks
    add(f"## 6. {SECTIONS[5]}")
    add("")
    add("Questions the template asks for every finding of this kind, not findings about this one:")
    add("")
    add(f"- {TO_CHECK} {CATEGORY_RISKS.get(f.category, 'Will this problem last long enough to build for it?')}")
    where = f"in {text(f.market)}" if f.market and f.market != "Global" else "in each market you choose"
    add(f"- {TO_CHECK} Does the product need a licence, regulator approval or a partner bank {where}?")
    add(f"- {TO_CHECK} Will it hold customers' money or personal data, and what would a leak cost?")
    if f.confidence == "user_complaint":
        add(f"- {TO_CHECK} The source is customer complaints that the company has not confirmed. "
            "Is the problem real at the scale they suggest?")
    add("")

    # 7. Open questions
    add(f"## 7. {SECTIONS[6]}")
    add("")
    add(f"- {TO_CHECK} Would the buyer pay to fix this, and how much?")
    add(f"- {TO_CHECK} What would show the product works? Pick one measure.")
    if f.key_date and f.key_date_label:
        add(f"- {TO_CHECK} What has to be ready before {f.key_date} ({KEY_DATE_LABELS[f.key_date_label].lower()})?")
    if seen.problem and len(seen.markets) > 1:
        add(f"- {TO_CHECK} The same problem appears in {', '.join(seen.markets)}. Start with one market or several?")
    add("")

    markdown = "\n".join(out).rstrip() + "\n"
    filename = f"prd-draft-{_slug(idea)}.md"
    return PrdDraft(finding_id=f.id, title=f"PRD draft: {' '.join(idea.split())}", filename=filename,
                    markdown=markdown)
