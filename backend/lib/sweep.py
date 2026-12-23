"""The sweep engine: Claude + live web search finds recent fintech problems, we dedupe and store them."""

import asyncio
import json
import logging
import os
import re
from typing import get_args

from anthropic import AsyncAnthropic
from pydantic import ValidationError

from lib.db import db
from models.schemas import Confidence, Finding, FindingPublic, KeyDateLabel, Market, SweepRun, is_iso_date, utcnow

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are Fintech Problem Radar, an analyst that scans the live web for real, recent problems in financial services: payments, banking, lending, cards, insurance and fintech apps.
You use web search to find concrete, sourced, recent (last 7 days preferred) items in four categories.

customer_pain: problems many customers complain about: failed payments, refund and chargeback fights, KYC lockouts, surprise fees, fraud and scam losses, poor support.
  Counts: a pattern of complaints about stuck refunds, frozen accounts, hidden fees or scam victims not being reimbursed.
  Does not count: one person's viral post with no wider pattern; a product review; a feature request.
regulation: new rules, guidelines, licences, consultations, enforcement actions and fines from financial regulators.
  Counts: a rule or guideline issued, a consultation opened, a licence granted or cancelled, a fine or ban imposed by a regulator.
  Does not count: a politician's or analyst's opinion; law-firm commentary with no new rule; rumours of a rule.
outage: payment, banking and UPI downtime, app bugs, broken flows, data breaches and security incidents.
  Counts: an app, bank, card network or payment system down or failing transactions; a data breach; a crypto exchange freezing withdrawals or being hacked.
  Does not count: planned maintenance announced in advance; a minor bug with no customer impact.
industry: shutdowns, layoffs, funding crunches, partner bank exits, pricing and business-model shocks.
  Counts: a fintech shutting down or cutting staff; a partner bank dropping fintech clients; a fee or pricing change that squeezes customers or fintechs.
  Does not count: routine funding rounds, product launches, partnerships or awards.

Never include, even when it is in the news:
- investment advice or tips;
- stock, bond or crypto price moves, token launches and market commentary (crypto outages, hacks and scams that hurt customers still count);
- company press releases, sponsored posts or promotional pieces that present a company's product as the answer;
- anything outside financial services, such as travel, retail or general technology news.

Every item MUST come from a real page you found in search; never invent sources or URLs.
If the source does not say something, use null or an empty list. Never guess dates, markets, companies or solutions.
Respond with ONLY a JSON array (no prose, no markdown fences)."""

ITEM_SCHEMA = """Each array element is an object with exactly these keys:
{"title": "short specific headline (max 110 chars)",
 "category": "customer_pain|regulation|outage|industry",
 "severity": 1-5 integer (5 = widespread/critical harm, 1 = minor/local),
 "market": one of "India","US","UK","EU","Singapore","Global" (Global only when it spans several markets), or null if the source does not make it clear,
 "confidence": "official" (the regulator's or company's own statement), "reported" (news coverage) or "user_complaint" (complaints, forums, social posts),
 "companies": ["only companies or regulators named in the source; [] if none"],
 "summary": "2-3 sentence factual story of the problem",
 "impact": "2-3 sentences on how hard it hits and the business/customer consequence",
 "who_affected": "one sentence naming who is hit",
 "buyer": "who might pay for a fix, e.g. 'mid-sized banks (head of payments)'",
 "product_idea": "one-line product idea that could solve it",
 "product_idea_detail": "3-4 sentences: the product, who pays, first feature to build",
 "existing_solutions": [{"name": "product already solving this", "url": "its page"}] only for products you actually found in search; [] if none,
 "source_url": "exact URL of the source article; for regulation, the regulator's own page when you found it",
 "source_name": "publication or regulator name",
 "published_date": "YYYY-MM-DD as shown on the source page, or null",
 "key_date": "YYYY-MM-DD when a rule takes effect or comments close, only if the source states it; otherwise null",
 "key_date_label": "takes_effect|comments_close|other, or null when key_date is null"}"""

MARKETS = get_args(Market)


def _key(title: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", title.lower()).split())[:90]


# What the AI may fill in. Anything else in its answer is ignored: the id, the review fields (status,
# published_at, reviewed_by, ...) and the correction note are set by the app, never taken from a web page.
AI_FIELDS = set(FindingPublic.model_fields) - {"id", "found_at", "sweep_id", "is_demo", "correction_note"}


def _clean_item(raw: dict) -> dict:
    """Tidy one AI item before it is checked. A small slip empties the bad field instead of losing the
    finding: keep only AI_FIELDS and text company names; empty a date that isn't a real YYYY-MM-DD date
    ("null", "Dec 2026"), and a market or confidence outside the allowed list; keep a key date only with
    a label; keep only existing solutions with a name and an http(s) link. region mirrors market until
    F7.1 removes it."""
    item = {k: v for k, v in raw.items() if k in AI_FIELDS}
    item["companies"] = [c for c in (raw.get("companies") or []) if isinstance(c, str)][:8]
    date = item.get("published_date")
    if not (isinstance(date, str) and is_iso_date(date)):
        item["published_date"] = None
    if item.get("market") not in MARKETS:
        item["market"] = None
    if item.get("confidence") not in get_args(Confidence):
        item["confidence"] = None
    key_date = item.get("key_date")
    if isinstance(key_date, str) and is_iso_date(key_date):
        if item.get("key_date_label") not in get_args(KeyDateLabel):
            item["key_date_label"] = "other"
    else:
        item["key_date"] = item["key_date_label"] = None
    if not isinstance(item.get("buyer"), str) or not item["buyer"].strip():
        item["buyer"] = None
    item["existing_solutions"] = [
        {"name": e["name"].strip(), "url": e["url"].strip()} for e in (raw.get("existing_solutions") or [])
        if isinstance(e, dict) and isinstance(e.get("name"), str) and e["name"].strip()
        and isinstance(e.get("url"), str) and e["url"].strip().startswith(("http://", "https://"))][:5]
    item["extra_sources"] = []  # filled by duplicate merging (F3.4), not by the AI
    item["region"] = item["market"] or ""
    return item


def _parse_items(text: str) -> list[dict]:
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end <= start:
        return []
    try:
        data = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return []
    return [d for d in data if isinstance(d, dict)]


async def _ask_model(prompt: str, session_id: str) -> str:
    """One model call with live web search; returns the text of the final answer."""
    messages: list[dict] = [{"role": "user", "content": prompt}]
    async with AsyncAnthropic(api_key=os.environ["ANTHROPIC_API_KEY"]) as client:
        for _ in range(4):  # a long search turn can pause; send it back so the model can finish
            async with client.messages.stream(
                model=os.environ.get("AI_MODEL") or "claude-sonnet-5-6", max_tokens=8000, system=SYSTEM_PROMPT,
                messages=messages, tools=[{"type": "web_search_20250305", "name": "web_search", "max_uses": 8}],
            ) as stream:
                reply = await stream.get_final_message()
            if reply.stop_reason != "pause_turn":
                break
            messages.append({"role": "assistant", "content": reply.content})
    logger.info("Model call %s: %s", session_id, reply.usage)
    return "".join(block.text for block in reply.content if block.type == "text")


async def running_sweep() -> dict | None:
    return await db.sweeps.find_one({"status": "running"}, {"_id": 0})


async def start_sweep(trigger: str) -> SweepRun:
    run = SweepRun(trigger=trigger)  # type: ignore[arg-type]
    await db.sweeps.insert_one(run.model_dump())
    return run


async def execute_sweep(run_id: str) -> None:
    """Runs one sweep to completion; always leaves the sweep doc completed or failed."""
    try:
        recent = await db.findings.find({"is_demo": False}, {"_id": 0, "title": 1, "source_url": 1}) \
            .sort("found_at", -1).limit(80).to_list(80)
        avoid = "\n".join(f"- {r['title']}" for r in recent[:50]) or "(none yet)"
        today = utcnow().strftime("%Y-%m-%d")
        prompt = (f"Today is {today}. Search the web now and find 8 to 12 distinct, real, recent fintech problems, "
                  f"covering all four categories, spread across India, the US, the UK, the EU and Singapore, plus global stories.\n"
                  f"Skip anything already on this list (same story):\n{avoid}\n\n{ITEM_SCHEMA}")
        text = await asyncio.wait_for(_ask_model(prompt, f"sweep-{run_id}"), timeout=600)
        items = _parse_items(text)
        seen_keys = {_key(r["title"]) for r in recent}
        seen_urls = {r.get("source_url") for r in recent}
        added = 0
        for raw in items:
            try:
                f = Finding(**_clean_item(raw), sweep_id=run_id, is_demo=False)
            except (ValidationError, TypeError):
                continue
            if not f.source_url.startswith("http") or _key(f.title) in seen_keys or f.source_url in seen_urls:
                continue
            if await db.findings.find_one({"is_demo": False, "$or": [{"dedupe_key": _key(f.title)}, {"source_url": f.source_url}]}):
                continue
            seen_keys.add(_key(f.title))
            seen_urls.add(f.source_url)
            await db.findings.insert_one({**f.model_dump(), "dedupe_key": _key(f.title)})
            added += 1
        await db.sweeps.update_one({"id": run_id}, {"$set": {
            "status": "completed", "finished_at": utcnow(), "found": len(items), "added": added,
            "error": None if items else "The model returned no parseable findings"}})
        logger.info("Sweep %s done: %s found, %s added", run_id, len(items), added)
    except Exception as exc:  # noqa: BLE001 — the sweep doc must never stay 'running'
        logger.exception("Sweep %s failed", run_id)
        await db.sweeps.update_one({"id": run_id}, {"$set": {
            "status": "failed", "finished_at": utcnow(), "error": str(exc)[:300]}})


async def fail_stale_sweeps() -> None:
    """A restart kills in-flight sweeps; mark them failed so a new one can start."""
    await db.sweeps.update_many({"status": "running"}, {"$set": {
        "status": "failed", "finished_at": utcnow(), "error": "Interrupted by a server restart"}})
