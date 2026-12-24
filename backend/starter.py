"""Real, sourced findings for a live board that has none yet, researched on 24 and 25 December 2026 without a paid
sweep.

They follow the sweep's rules (lib/sweep.py): the same clean-up, the same list of official sources and the same
source page check, which drops anything more than 14 days old. No AI is called, so the claim check has not run and
every one waits in Admin > Review: an editor compares it with its source page, then approves or rejects it."""

import json
import logging
from pathlib import Path

from lib.db import db
from lib.dedupe import clean_url
from lib.sweep import _check, _clean_item, _decide, _key, _source_problem
from models.schemas import ClaimCheck, Finding, SourceCheck

logger = logging.getLogger(__name__)

STARTER_ID = "starter-2026-12-24"  # stored as sweep_id, so these can be told apart from a sweep's findings
ITEMS = Path(__file__).parent / "starter_findings.json"
NOT_COMPARED = "not run: researched without the AI check; compare each claim with the source page"


def load_items() -> list[dict]:
    return json.loads(ITEMS.read_text(encoding="utf-8"))


async def add_starter_findings() -> int:
    """Put the findings in the review queue, only while no sweep has saved a live finding. Each is added once,
    whatever an editor decided about it, so a restart part-way through picks up the ones still missing."""
    if await db.findings.find_one({"is_demo": False, "sweep_id": {"$ne": STARTER_ID}}, {"_id": 1}) is not None:
        return 0
    robots: dict = {}
    added = 0
    for raw in load_items():
        f = Finding(**_clean_item(raw), sweep_id=STARTER_ID, is_demo=False)
        problem = _source_problem(f)
        if problem:
            logger.warning("Starter finding skipped, %r: %s", f.title[:80], problem)
            continue
        url_key = clean_url(f.source_url)
        if await db.findings.find_one({"is_demo": False, "url_key": url_key}, {"_id": 1}) is not None:
            continue
        check = await _check(f.source_url, f.published_date, robots)
        if check.outcome == "rejected":
            logger.info("Starter finding skipped, %r: %s", f.title[:80], check.reason)
            continue
        if check.page_date:
            f.published_date = check.page_date
        f.source_check = SourceCheck(outcome=check.outcome, reason=check.reason, http_status=check.http_status,
                                     page_date=check.page_date)
        f.claim_check = ClaimCheck(outcome="review", reason=NOT_COMPARED)
        _decide(f)  # never publishes: the claim check has not passed
        await db.findings.insert_one({**f.model_dump(), "dedupe_key": _key(f.title), "url_key": url_key})
        added += 1
    logger.info("Added %s starter findings to the review queue", added)
    return added


async def add_if_empty() -> None:
    """Run in the background at startup; a failure is logged and never stops the site."""
    try:
        await add_starter_findings()
    except Exception:
        logger.exception("Could not add the starter findings")
