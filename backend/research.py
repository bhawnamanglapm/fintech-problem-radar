"""Findings researched outside the app (by a scheduled Claude task), put in the review queue without a paid sweep.

They follow the sweep's rules (lib/sweep.py): the same clean-up, the same list of official sources, the same duplicate
checks and the same source page check, which drops anything more than 14 days old. No AI is called, so the claim check
has not run and nothing publishes by itself: each one waits in Admin > Review for an editor. An item can carry
source_review: the task's own comparison with the source page, {"verdict": "safe" | "fix", "note": "..."}. It is
shown to the editor as advice.

    python research.py FILE     check a batch file's format and rules; needs no database, network or keys"""

import json
import logging
import os
import sys
from pathlib import Path

if __name__ == "__main__":  # the check never connects; lib.db only needs the names to exist
    os.environ.setdefault("MONGO_URL", "mongodb://localhost:27017")
    os.environ.setdefault("DB_NAME", "not_used")

from pydantic import ValidationError

from lib.db import db
from lib.dedupe import clean_url, same_story
from lib.sweep import _check, _clean_item, _decide, _key, _load_seen, _source_problem
from models.schemas import ClaimCheck, Finding, SourceCheck, SourceReview

logger = logging.getLogger(__name__)

MAX_ITEMS = 15   # findings taken from one batch
NOT_COMPARED = "not run: researched without the AI check; compare each claim with the source page"


def read_item(raw, batch_id: str) -> tuple[Finding | None, str | None]:
    """The finding, or why it can't be used."""
    if not isinstance(raw, dict):
        return None, "not an object"
    try:
        f = Finding(**_clean_item(raw), sweep_id=batch_id, is_demo=False)
        if raw.get("source_review") is not None:
            f.source_review = SourceReview.model_validate(raw["source_review"])
    except (ValidationError, TypeError) as exc:
        return None, f"wrong or missing fields ({type(exc).__name__}: {str(exc)[:200]})"
    return f, _source_problem(f) or (None if clean_url(f.source_url) else "source_url is not a web address")


async def queue_findings(items: list, batch_id: str) -> int:
    """Save the usable, new findings of one batch as pending. Returns how many were added."""
    seen = await _load_seen()
    added = 0
    for raw in items[:MAX_ITEMS]:
        f, problem = read_item(raw, batch_id)
        if problem:
            logger.warning("Research %s: skipped %r: %s", batch_id, f.title[:80] if f else "item", problem)
            continue
        key, url_key, story = _key(f.title), clean_url(f.source_url), f.model_dump()
        if (key in seen.title_keys or url_key in seen.url_keys or any(same_story(story, p) for p in seen.pool)
                or await db.findings.find_one({"is_demo": False, "$or": [{"dedupe_key": key}, {"url_key": url_key}]},
                                              {"_id": 1})):
            logger.info("Research %s: skipped %r: already on the site", batch_id, f.title[:80])
            continue
        check = await _check(f.source_url, f.published_date, seen.robots)
        if check.outcome == "rejected":
            logger.info("Research %s: skipped %r: %s", batch_id, f.title[:80], check.reason)
            continue
        if check.page_date:
            f.published_date = check.page_date
        f.source_check = SourceCheck(outcome=check.outcome, reason=check.reason, http_status=check.http_status,
                                     page_date=check.page_date)
        f.claim_check = ClaimCheck(outcome="review", reason=NOT_COMPARED)
        _decide(f)  # never publishes: the claim check has not passed
        story = f.model_dump()
        await db.findings.insert_one({**story, "dedupe_key": key, "url_key": url_key})
        seen.title_keys.add(key)
        seen.url_keys.add(url_key)
        seen.pool.append({**story, "extra_sources": []})
        added += 1
    logger.info("Research %s: added %s of %s findings to the review queue", batch_id, added, len(items))
    return added


def main(path: str) -> int:
    items = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_ITEMS:
        print(f"The file must be a list of 1 to {MAX_ITEMS} findings")
        return 1
    bad = 0
    for i, raw in enumerate(items, 1):
        f, problem = read_item(raw, "check")
        if f and not problem:
            missing = [k for k in ("market", "confidence", "buyer", "published_date", "source_name") if not getattr(f, k)]
            problem = f"missing or not allowed: {', '.join(missing)}" if missing else None
            if f.source_review and f.source_review.verdict == "reject":
                problem = "the source does not support it: leave it out"
            if f.source_review and f.source_review.verdict == "fix" and not f.source_review.note.strip():
                problem = "source_review says fix, without a note saying what to change"
            if len(f.title) > 110:
                problem = "the title is over 110 characters"
        bad += bool(problem)
        print(f"{i}. {'PROBLEM: ' + problem if problem else 'ok'} | {f.title if f else '?'}")
    print("All good" if not bad else f"{bad} to fix")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python research.py FILE")
    raise SystemExit(main(sys.argv[1]))
