"""PRD drafts (F14.1): the template's sections (F14.1a), a draft made from saved fields only with its facts, assumptions
and questions marked (F14.1b), and the routes behind the copy and download buttons (F14.1c). Free: no AI call."""

import os
import re
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

from lib import prd
from lib.members import board_access
from models.schemas import Finding, FindingPublic, Link, ProblemGroup, RelatedFinding, SeenBefore, utcnow
from routers import prd as prd_routes
from tests.conftest import API_URL

ENV = {**dotenv_values(Path(__file__).parent.parent / ".env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"], tz_aware=True)[ENV["DB_NAME"]]
SITE = "https://radar.example"
TODAY = date(2026, 12, 24)
SOURCE = "https://news.example/upi-outage"


def _finding(**over) -> FindingPublic:
    fields = dict(title="UPI payments fail at Sample Wallet", category="outage", severity=4, market="India",
                  confidence="reported", companies=["Sample Wallet", "Sample Shop"],
                  summary="Payments timed out for 3 hours on 2 December.", impact="About 40,000 orders were lost.",
                  who_affected="Wallet users paying by UPI.", product_idea="Stuck payment tracker",
                  product_idea_detail="Shows each customer when the money comes back.",
                  buyer="Heads of payments at wallets", source_url=SOURCE, source_name="Example News",
                  published_date="2026-12-02",
                  existing_solutions=[Link(name="Refund Watch", url="https://refundwatch.example/")],
                  extra_sources=[Link(name="Trade Weekly", url="https://trade.example/upi")])
    return FindingPublic(**{**fields, **over})


def _draft(finding=None, seen=None):
    return prd.build(finding or _finding(), seen or SeenBefore(), SITE, TODAY)


def _links(markdown: str) -> list[str]:
    """Every link target in the Markdown; an escaped \\[ never starts a link."""
    return re.findall(r"(?<!\\)\[(?:\\.|[^\]\\])*\]\(([^)\s]*)\)", markdown)


# ---------- the template (F14.1a) ----------

def test_the_draft_has_the_seven_sections_in_order():
    md = _draft().markdown
    headings = re.findall(r"^## (\d)\. (.+)$", md, re.M)
    assert headings == [(str(i + 1), name) for i, name in enumerate(prd.SECTIONS)]
    assert prd.SECTIONS == ("Problem", "Evidence", "Users", "Existing solutions", "Idea", "Risks", "Open questions")
    assert md.startswith("# PRD draft: Stuck payment tracker\n")


def test_the_header_links_back_to_the_finding_and_explains_the_marks():
    f = _finding()
    md = _draft(f).markdown
    assert f"[UPI payments fail at Sample Wallet]({SITE}/finding/{f.id})" in md
    assert "on 2026-12-24" in md and "**Assumption**" in md and "**To check**" in md
    assert "| Source | [Example News](https://news.example/upi-outage) (published 2026-12-02) |" in md
    assert "| Severity | 4 of 5 (High), the AI model's rating |" in md
    assert "made-up sample" not in md


# ---------- saved fields only, marked (F14.1b) ----------

def test_facts_link_to_the_source_and_ai_suggestions_are_assumptions():
    md = _draft().markdown
    assert f"Payments timed out for 3 hours on 2 December. ([source]({SOURCE}))" in md
    assert f"- Impact: About 40,000 orders were lost. ([source]({SOURCE}))" in md
    assert f"- Who is affected: Wallet users paying by UPI. ([source]({SOURCE}))" in md
    assert f"- Companies named: Sample Wallet, Sample Shop ([source]({SOURCE}))" in md
    assert "- Who might pay: Heads of payments at wallets. **Assumption:** Suggested by the AI model" in md
    solutions = md.split("## 4. Existing solutions")[1].split("## 5.")[0]
    assert "**Assumption:** The AI model suggested these" in solutions
    assert "- [Refund Watch](https://refundwatch.example/)" in solutions
    idea = md.split("## 5. Idea")[1].split("## 6.")[0]
    assert "**Stuck payment tracker**" in idea and "**Assumption:** The idea is the AI model's suggestion" in idea
    assert "- Also covered by: [Trade Weekly](https://trade.example/upi)" in md


def test_every_number_and_link_comes_from_the_finding_or_the_radar():
    """No new facts: a number or a web address in the draft is either from the finding's saved fields, today's date,
    the template's own numbering, or a link back to the radar."""
    f = _finding()
    md = _draft(f).markdown
    saved = " ".join(str(v) for v in f.model_dump(mode="json").values())
    template = {"1", "2", "3", "4", "5", "6", "7", "2026", "12", "24"}  # section numbers, "of 5", today
    for number in re.findall(r"\d[\d,]*", md.replace(f.id, "")):
        number = number.rstrip(",")
        assert number in saved or number in template, number
    allowed = {SOURCE, "https://trade.example/upi", "https://refundwatch.example/", f"{SITE}/finding/{f.id}"}
    assert set(_links(md)) == allowed


def test_the_same_finding_always_gives_the_same_draft():
    f = _finding()
    assert _draft(f) == _draft(f)


def test_risks_and_open_questions_are_questions_for_the_kind_of_finding():
    for category, question in prd.CATEGORY_RISKS.items():
        risks = _draft(_finding(category=category)).markdown.split("## 6. Risks")[1].split("## 7.")[0]
        assert f"- **To check:** {question}" in risks
        assert question.endswith("?")
        assert "Does the product need a licence, regulator approval or a partner bank in India?" in risks
    assert "Does the product need a licence, regulator approval or a partner bank in each market you choose?" \
        in _draft(_finding(market="Global")).markdown
    complaint = _draft(_finding(confidence="user_complaint")).markdown
    assert "The source is customer complaints that the company has not confirmed." in complaint
    assert "customer complaints" not in _draft().markdown
    for line in _draft().markdown.splitlines():
        if "**To check:**" in line:
            assert "?" in line or "Look for" in line or "Talk to" in line, line


def test_optional_parts_appear_only_when_saved():
    bare = _finding(impact="", who_affected="", buyer=None, existing_solutions=[], extra_sources=[], companies=[],
                    product_idea_detail="", confidence=None, market=None, published_date=None)
    md = _draft(bare).markdown
    assert "Impact:" not in md and "Companies named" not in md and "Also covered by" not in md
    assert "- **To check:** Who is affected? The finding does not say." in md
    assert "- **To check:** Who would pay for a fix?" in md
    assert "- None recorded. **To check:** Look for existing products before you build." in md
    assert "| Market | Not recorded |" in md and "Source type" not in md and "(published" not in md

    dated = _finding(key_date="2027-04-01", key_date_label="takes_effect", category="regulation",
                     correction_note="The fine was 2 million, not 20 million.",
                     corrected_at=datetime(2026, 12, 20, tzinfo=timezone.utc))
    md = _draft(dated).markdown
    assert f"- Takes effect: 2027-04-01 ([source]({SOURCE}))" in md
    assert "- Corrected by the radar's editors on 2026-12-20: The fine was 2 million, not 20 million." in md
    assert "- **To check:** What has to be ready before 2027-04-01 (takes effect)?" in md


def test_seen_before_findings_and_their_markets():
    f = _finding()
    other = RelatedFinding(id="older-one", title="UPI failures at Sample Bank", category="outage", market="UK",
                           found_at=datetime(2026, 11, 1, tzinfo=timezone.utc), published_date="2026-10-31")
    seen = SeenBefore(problem="UPI payments failing while money is debited", total=2, markets=["India", "UK"],
                      earlier=[other])
    md = _draft(f, seen).markdown
    assert ('- Seen before: the radar links 2 published findings to the problem '
            '"UPI payments failing while money is debited", across India, UK:') in md
    assert f"  - [UPI failures at Sample Bank]({SITE}/finding/older-one) (UK, 2026-10-31)" in md
    assert "- **To check:** The same problem appears in India, UK. Start with one market or several?" in md
    assert "Seen before" not in _draft(f).markdown and "same problem appears" not in _draft(f).markdown


def test_a_demo_draft_says_it_is_a_sample_and_links_to_the_demo_board():
    f = _finding(is_demo=True)
    md = _draft(f).markdown
    assert "> This finding is a made-up sample from the demo board, not a real event." in md
    assert f"({SITE}/demo/finding/{f.id})" in md


def test_without_app_url_the_links_back_are_paths():
    f = _finding()
    assert f"](/finding/{f.id})" in prd.build(f, SeenBefore(), "", TODAY).markdown
    assert prd.radar_link("x", "", "/finding/../javascript:alert(1)") == "x"  # only plain paths


# ---------- text from web pages can't change the document ----------

def test_finding_text_cannot_add_links_images_html_or_structure():
    hostile = ("See [click](https://evil.example) ![x](https://evil.example/x.png) <script>alert(1)</script> "
               "| cell | **bold** `code`\n## Not a heading")
    f = _finding(summary=hostile, title="# Title [x](https://evil.example)", product_idea="> quote <b>idea</b>",
                 companies=["Evil | Co", "[Bank](https://evil.example)"], buyer="<img src=x onerror=alert(1)>")
    md = _draft(f).markdown
    assert "evil.example" not in " ".join(_links(md))
    assert re.search(r"(?<!\\)<", md) is None  # every < is escaped, so no HTML
    assert "\n## Not a heading" not in md and "\\#\\# Not a heading" not in md  # one line, # escaped only at the start
    assert md.startswith("# PRD draft: \\> quote \\<b\\>idea\\</b\\>\n")
    assert "Evil \\| Co" in md
    headings = re.findall(r"^## ", md, re.M)
    assert len(headings) == 7
    table = [line for line in md.splitlines() if line.startswith("| Finding |")]
    assert table == ["| Finding | \\# Title \\[x\\](https://evil.example) |"]


@pytest.mark.parametrize("address", ["javascript:alert(1)", "data:text/html,<b>x</b>", "ftp://files.example/a",
                                     "https://ok.example/a b", ""])
def test_only_http_addresses_become_links(address):
    f = _finding(source_url=address, existing_solutions=[Link(name="Tool", url="https://tool.example/")])
    md = _draft(f).markdown
    assert all(t.startswith(("https://", "http://")) for t in _links(md))
    assert "[source](" not in md
    assert "| Source | Example News (published 2026-12-02) |" in md


def test_brackets_in_an_address_cannot_end_the_link():
    assert prd.url("https://en.example/wiki/Fee_(bank)") == "https://en.example/wiki/Fee_%28bank%29"
    assert prd.link("Fee (bank)", "https://en.example/wiki/Fee_(bank)") == \
        "[Fee (bank)](https://en.example/wiki/Fee_%28bank%29)"


def test_the_file_name():
    assert _draft().filename == "prd-draft-stuck-payment-tracker.md"
    assert _draft(_finding(product_idea="ÜPI — 100% fix!!")).filename == "prd-draft-pi-100-fix.md"
    assert _draft(_finding(product_idea="???")).filename == "prd-draft-finding.md"
    assert len(_draft(_finding(product_idea="word " * 40)).filename) <= len("prd-draft-.md") + 60


# ---------- the routes (F14.1c) ----------

@pytest.fixture
def tagged():
    tag = f"prdtest{uuid.uuid4().hex[:8]}"
    yield tag
    ids = [d["id"] for d in DB.findings.find({"title": {"$regex": tag}}, {"id": 1})]
    DB.problem_groups.delete_many({"problem": {"$regex": tag}})
    DB.findings.delete_many({"id": {"$in": ids}})


def _store(title, *, status="published", is_demo=False, group_id=None, days_ago=0.0) -> str:
    fields = dict(title=title, category="outage", severity=3, market="India", confidence="reported",
                  companies=["Sample Bank"], summary=f"{title}.", product_idea=f"{title} idea",
                  source_url=f"https://example.com/{uuid.uuid4().hex}", status=status, is_demo=is_demo,
                  group_id=group_id, found_at=utcnow() - timedelta(days=days_ago))
    if status == "published":
        fields["published_at"] = fields["found_at"]
    if status in ("rejected", "withdrawn"):
        fields["review_reason"] = "test"
    f = Finding(**fields)
    DB.findings.insert_one(f.model_dump())
    return f.id


def test_only_published_findings_have_a_draft(tagged):
    demo = _store(f"{tagged} demo", is_demo=True)
    live = _store(f"{tagged} live")
    hidden = [_store(f"{tagged} {s}", status=s) for s in ("pending", "withdrawn", "rejected")]
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        r = anon.get(f"/demo/findings/{demo}/prd")
        assert r.status_code == 200
        body = r.json()
        assert set(body) == {"finding_id", "title", "filename", "markdown"}
        assert body["finding_id"] == demo and body["title"] == f"PRD draft: {tagged} demo idea"
        assert body["filename"] == f"prd-draft-{tagged}-demo-idea.md"
        assert "made-up sample" in body["markdown"]
        assert anon.get(f"/demo/findings/{live}/prd").status_code == 404  # a live finding on the demo route
        for fid in [*hidden, "no-such-finding"]:
            assert anon.get(f"/demo/findings/{fid}/prd").status_code == 404
        if ENV.get("PRO_GATE", "off").strip().lower() not in ("on", "true", "1", "yes"):  # as the server reads it
            r = anon.get(f"/findings/{live}/prd")
            assert r.status_code == 200 and "made-up sample" not in r.json()["markdown"]
            assert anon.get(f"/findings/{demo}/prd").status_code == 404
            for fid in hidden:
                assert anon.get(f"/findings/{fid}/prd").status_code == 404


def test_the_draft_includes_the_findings_seen_before(tagged):
    group = ProblemGroup(problem=f"{tagged} repeated failures")
    DB.problem_groups.insert_one(group.model_dump())
    older = _store(f"{tagged} older", is_demo=True, group_id=group.id, days_ago=10)
    newer = _store(f"{tagged} newer", is_demo=True, group_id=group.id)
    _store(f"{tagged} held", is_demo=True, group_id=group.id, status="pending", days_ago=5)
    with httpx.Client(base_url=API_URL, timeout=30) as anon:
        md = anon.get(f"/demo/findings/{newer}/prd").json()["markdown"]
    assert f'the radar links 2 published findings to the problem "{tagged} repeated failures"' in md
    assert f"/demo/finding/{older})" in md
    assert "held" not in md  # a pending finding in the group stays out


def test_the_live_draft_follows_the_board_rules():
    routes = {r.path: r for r in prd_routes.router.routes}
    live = routes["/findings/{finding_id}/prd"]
    assert any(d.call is board_access for d in live.dependant.dependencies)
    demo = routes["/demo/findings/{finding_id}/prd"]
    assert not any(d.call is board_access for d in demo.dependant.dependencies)
