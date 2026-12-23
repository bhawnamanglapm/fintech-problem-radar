"""The sweep engine: Claude + live web search finds recent fintech problems, we dedupe and store them."""

import asyncio
import json
import logging
import os
import re

from anthropic import AsyncAnthropic
from pydantic import ValidationError

from lib.db import db
from models.schemas import Finding, FindingPublic, SweepRun, is_iso_date, utcnow

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are Fintech Problem Radar, an analyst that scans the live web for real, recent problems in financial services: payments, banking, lending, cards, insurance and fintech apps.
You use web search to find concrete, sourced, recent (last 7 days preferred) items in four categories:
- customer_pain: failed payments, refund and chargeback fights, KYC lockouts, surprise fees, fraud and scam losses, poor support that customers complain about
- regulation: new rules, guidelines, licences, enforcement actions and fines from financial regulators
- outage: payment, banking and UPI downtime, app bugs, broken flows, data breaches and security incidents
- industry: shutdowns, layoffs, funding crunches, partner bank exits, pricing and business-model shocks
Every item MUST come from a real page you found in search; never invent sources or URLs.
Respond with ONLY a JSON array (no prose, no markdown fences)."""

ITEM_SCHEMA = """Each array element is an object with exactly these keys:
{"title": "short specific headline (max 110 chars)",
 "category": "customer_pain|regulation|outage|industry",
 "severity": 1-5 integer (5 = widespread/critical harm, 1 = minor/local),
 "region": one of "India","South Asia","Southeast Asia","Middle East","Europe","North America","Latin America","Africa","East Asia","Oceania","Global",
 "companies": ["affected companies/regulators, e.g. PhonePe, Paytm, HDFC Bank, Revolut, Chime, RBI"],
 "summary": "2-3 sentence factual story of the problem",
 "impact": "2-3 sentences on how hard it hits and the business/customer consequence",
 "who_affected": "one sentence naming who is hit",
 "product_idea": "one-line product idea that could solve it",
 "product_idea_detail": "3-4 sentences: the product, who pays, first feature to build",
 "source_url": "exact URL of the source article",
 "source_name": "publication name",
 "published_date": "YYYY-MM-DD or null"}"""


def _key(title: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", title.lower()).split())[:90]


# What the AI may fill in. Anything else in its answer is ignored: the id, the review fields (status,
# published_at, reviewed_by, ...) and the correction note are set by the app, never taken from a web page.
AI_FIELDS = set(FindingPublic.model_fields) - {"id", "found_at", "sweep_id", "is_demo", "correction_note"}


def _clean_item(raw: dict) -> dict:
    """Tidy one AI item before it is checked: keep only AI_FIELDS and text company names, and drop a
    publication date that isn't a real YYYY-MM-DD date ("null", "Dec 2026") rather than lose the finding."""
    item = {k: v for k, v in raw.items() if k in AI_FIELDS}
    item["companies"] = [c for c in (raw.get("companies") or []) if isinstance(c, str)][:8]
    date = item.get("published_date")
    if not (isinstance(date, str) and is_iso_date(date)):
        item["published_date"] = None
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
                  f"covering all four categories, with a strong share from India and South Asia plus global items.\n"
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
