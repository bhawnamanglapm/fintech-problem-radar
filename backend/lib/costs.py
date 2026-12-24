"""What the AI costs (F11.2): every model call's tokens and web searches, priced from the table below, saved per
category with the sweep, and a monthly limit that stops new sweeps.

How a call is counted: lib/sweep.py and lib/checks.py call record() with each reply's usage. A sweep collects
them per category with collecting(); outside a sweep (the quality scorer, tests) record() does nothing.
A call cut off by the sweep's time limit returns no usage, so its tokens can't be counted; that call is billed
for what it used, so the saved cost can be a little low after a timeout.
"""

import logging
import os
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime
from typing import Iterator, Optional

from models.schemas import AIUsage, Spend, utcnow

logger = logging.getLogger(__name__)

# US dollars per million tokens (input, output), from the Claude API model table cached 2026-12-10.
PRICES: dict[str, tuple[float, float]] = {
    "claude-fable-5-2": (8.00, 40.00),
    "claude-fable-5-1": (10.00, 50.00),
    "claude-fable-5": (10.00, 50.00),
    "claude-opus-5-6": (4.00, 20.00),
    "claude-opus-5-5": (4.00, 20.00),
    "claude-opus-5": (5.00, 25.00),
    "claude-opus-4-8": (5.00, 25.00),
    "claude-opus-4-7": (5.00, 25.00),
    "claude-opus-4-6": (5.00, 25.00),
    "claude-sonnet-5-6": (2.00, 10.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-sonnet-5": (2.00, 10.00),
    "claude-sonnet-4-6": (3.00, 15.00),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-haiku-4-5": (1.00, 5.00),
}
# Claude Haiku 5.5 costs more per token when one prompt is over 100K tokens (same table).
LONG_PROMPT = {"claude-haiku-5-5": (100_000, (0.50, 2.50))}
# "$10 USD per 1,000 searches, plus standard token costs" (web search tool page, read 2026-12-24).
SEARCH_PRICE = 10.00 / 1000
# A model not in the table is priced as the dearest one in it, so the limit errs towards stopping early.
FALLBACK = max(PRICES.values(), key=lambda p: p[0] + p[1])

DEFAULT_MONTHLY_LIMIT = 30.0  # US dollars; a starting value to change, not a measured cost


def _n(value) -> int:
    return int(value or 0)


def call_cost(model: str, input_tokens: int, output_tokens: int, cache_tokens: int, searches: int) -> tuple[float, bool]:
    """(dollars, estimated) for one call. Prompt-cache tokens are priced as plain input: the app never turns
    caching on, so any there make the figure an estimate."""
    known = model in PRICES
    pin, pout = PRICES.get(model, FALLBACK)
    limit, dearer = LONG_PROMPT.get(model, (None, None))
    if limit is not None and input_tokens + cache_tokens > limit:
        pin, pout = dearer
    dollars = ((input_tokens + cache_tokens) * pin + output_tokens * pout) / 1e6 + searches * SEARCH_PRICE
    return dollars, (not known) or cache_tokens > 0


def add_call(total: AIUsage, usage) -> None:
    """Add one reply's usage (the SDK's Usage object) to `total`."""
    tools = getattr(usage, "server_tool_use", None)
    searches = _n(getattr(tools, "web_search_requests", 0)) if tools is not None else 0
    cache = _n(getattr(usage, "cache_creation_input_tokens", 0)) + _n(getattr(usage, "cache_read_input_tokens", 0))
    inp, out = _n(getattr(usage, "input_tokens", 0)), _n(getattr(usage, "output_tokens", 0))
    dollars, estimated = call_cost(total.model, inp, out, cache, searches)
    total.calls += 1
    total.input_tokens += inp
    total.output_tokens += out
    total.cache_tokens += cache
    total.searches += searches
    total.cost_usd = round(total.cost_usd + dollars, 6)
    total.estimated = total.estimated or estimated


_sink: ContextVar[Optional[dict]] = ContextVar("ai_usage", default=None)


@contextmanager
def collecting() -> Iterator[dict[tuple[str, str], AIUsage]]:
    """Collect every AI call made inside the block, by (purpose, model)."""
    sink: dict[tuple[str, str], AIUsage] = {}
    token = _sink.set(sink)
    try:
        yield sink
    finally:
        _sink.reset(token)


def record(purpose: str, model: str, usage) -> None:
    sink = _sink.get()
    if sink is None or usage is None:
        return
    try:
        total = sink.setdefault((purpose, model), AIUsage(purpose=purpose, model=model))  # type: ignore[arg-type]
        add_call(total, usage)
    except Exception:  # noqa: BLE001 - counting must never break a sweep
        logger.exception("Could not count an AI call's usage")


# ---------- the monthly limit (F11.2b) ----------

def monthly_limit() -> float:
    raw = os.environ.get("MONTHLY_AI_LIMIT_USD", "").strip()
    if not raw:
        return DEFAULT_MONTHLY_LIMIT
    try:
        value = float(raw)
    except ValueError:
        value = -1
    if value < 0:
        logger.warning("MONTHLY_AI_LIMIT_USD=%r is not a number of dollars; using %s", raw, DEFAULT_MONTHLY_LIMIT)
        return DEFAULT_MONTHLY_LIMIT
    return value


def month_start(now: datetime) -> datetime:
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


async def month_spend(now: Optional[datetime] = None) -> Spend:
    """The sweeps started this UTC month, their cost, and whether the limit is reached. A limit of 0 stops
    every sweep."""
    from lib.db import db  # here, so the claim check (lib/checks.py) can count usage without a database

    now = now or utcnow()
    spent, sweeps, estimated = 0.0, 0, False
    async for s in db.sweeps.find({"started_at": {"$gte": month_start(now)}},
                                  {"_id": 0, "cost_usd": 1, "cost_estimated": 1}):
        sweeps += 1
        spent += float(s.get("cost_usd") or 0)
        estimated = estimated or bool(s.get("cost_estimated"))
    limit = monthly_limit()
    return Spend(month=now.strftime("%Y-%m"), spent_usd=round(spent, 4), limit_usd=limit, sweeps=sweeps,
                 estimated=estimated, reached=spent >= limit)
