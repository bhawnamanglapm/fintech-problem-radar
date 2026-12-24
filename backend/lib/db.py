"""Shared Mongo handle — import `client`/`db` from here (server.py, routers, seed.py)."""

import logging
import os
from datetime import timezone
from pathlib import Path

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ASCENDING, DESCENDING, IndexModel

load_dotenv(Path(__file__).parent.parent / ".env")

mongo_url = os.environ["MONGO_URL"]
# Mongo stores UTC; reading it back as timezone-aware UTC makes the API send times with their zone, so a
# browser outside UTC doesn't read them as local time (they showed 5.5 hours off in India).
client = AsyncIOMotorClient(mongo_url, tz_aware=True, tzinfo=timezone.utc)
db = client[os.environ["DB_NAME"]]

logger = logging.getLogger(__name__)

# One entry per collection: every field a route filters, sorts, or dedupes on. Applied by ensure_indexes() at startup.
INDEXES: dict[str, list[IndexModel]] = {
    "findings": [
        IndexModel([("id", ASCENDING)], name="id", unique=True),
        IndexModel([("is_demo", ASCENDING), ("found_at", DESCENDING)], name="demo_found"),
        IndexModel([("is_demo", ASCENDING), ("severity", DESCENDING), ("found_at", DESCENDING)], name="demo_sev"),
        IndexModel([("is_demo", ASCENDING), ("category", ASCENDING), ("found_at", DESCENDING)], name="demo_cat"),
        IndexModel([("dedupe_key", ASCENDING)], name="dedupe_key"),
        IndexModel([("source_url", ASCENDING)], name="source_url"),
        IndexModel([("url_key", ASCENDING)], name="url_key"),  # cleaned link, for duplicates (F3.4)
        IndexModel([("status", ASCENDING), ("published_at", DESCENDING)], name="status_published"),
        IndexModel([("is_demo", ASCENDING), ("status", ASCENDING), ("found_at", DESCENDING)], name="public_found"),
        IndexModel([("market", ASCENDING), ("found_at", DESCENDING)], name="market_found"),
        IndexModel([("group_id", ASCENDING)], name="group_id", sparse=True),  # problem history (F13)
    ],
    # Findings about the same underlying problem (F13); members point here with findings.group_id.
    "problem_groups": [
        IndexModel([("id", ASCENDING)], name="id", unique=True),
        IndexModel([("is_demo", ASCENDING)], name="is_demo"),
    ],
    # Every editor change to a finding (F5.2c): who, what, when and why.
    "finding_reviews": [
        IndexModel([("id", ASCENDING)], name="id", unique=True),
        IndexModel([("finding_id", ASCENDING), ("at", DESCENDING)], name="finding_at"),
    ],
    # Readers' "Report an error" messages (F5.4c).
    "error_reports": [
        IndexModel([("id", ASCENDING)], name="id", unique=True),
        IndexModel([("status", ASCENDING), ("at", DESCENDING)], name="status_at"),
        IndexModel([("finding_id", ASCENDING)], name="finding_id"),
    ],
    # What each person's daily email held (F8.1b): one row per person and finding, so nothing is sent twice.
    "sent_findings": [
        IndexModel([("user_id", ASCENDING), ("finding_id", ASCENDING)], name="user_finding", unique=True),
    ],
    # One row per person per day (F8.2): the once-a-day guard and what happened (sent, skipped, failed).
    "digest_sends": [
        IndexModel([("user_id", ASCENDING), ("day", ASCENDING)], name="user_day", unique=True),
        IndexModel([("day", ASCENDING), ("status", ASCENDING)], name="day_status"),
    ],
    # Resend webhook ids already handled (F8.3b); kept a week, longer than Resend retries.
    "email_events": [
        IndexModel([("id", ASCENDING)], name="id", unique=True),
        IndexModel([("at", ASCENDING)], name="expires", expireAfterSeconds=7 * 24 * 3600),
    ],
    # "Was this useful?" (F10.1): one row per person and finding.
    "votes": [
        IndexModel([("user_id", ASCENDING), ("finding_id", ASCENDING)], name="user_finding", unique=True),
        IndexModel([("at", DESCENDING)], name="at"),
    ],
    # Product events (F10.2); deleted after about 13 months.
    "events": [
        IndexModel([("at", ASCENDING)], name="expires", expireAfterSeconds=395 * 24 * 3600),
        IndexModel([("name", ASCENDING), ("at", DESCENDING)], name="name_at"),
        IndexModel([("user_id", ASCENDING)], name="user_id", sparse=True),
    ],
    "digest_runs": [
        IndexModel([("at", DESCENDING)], name="at"),
    ],
    # Failure alerts (F11.1a): one per key, so the same problem is never sent twice.
    "alerts": [
        IndexModel([("key", ASCENDING)], name="key", unique=True),
        IndexModel([("at", DESCENDING)], name="at"),
    ],
    "sweeps": [
        IndexModel([("id", ASCENDING)], name="id", unique=True),
        IndexModel([("status", ASCENDING), ("started_at", DESCENDING)], name="status_started"),
        IndexModel([("started_at", DESCENDING)], name="started"),
    ],
    "users": [
        IndexModel([("user_id", ASCENDING)], name="user_id", unique=True),
        IndexModel([("unsub_token", ASCENDING)], name="unsub_token"),
        IndexModel([("subscription.id", ASCENDING)], name="subscription_id"),
        IndexModel([("env", ASCENDING), ("created_at", DESCENDING)], name="env_created"),
        IndexModel([("email", ASCENDING)], name="email", unique=True,
                   partialFilterExpression={"email": {"$type": "string", "$gt": ""}}),
    ],
    # Sign-in (lib/auth.py). expires_at + expireAfterSeconds=0: MongoDB deletes each row once it has expired.
    "sessions": [
        IndexModel([("token_hash", ASCENDING)], name="token_hash", unique=True),
        IndexModel([("user_id", ASCENDING)], name="user_id"),
        IndexModel([("expires_at", ASCENDING)], name="expires", expireAfterSeconds=0),
    ],
    "login_tokens": [
        IndexModel([("token_hash", ASCENDING)], name="token_hash", unique=True),
        IndexModel([("expires_at", ASCENDING)], name="expires", expireAfterSeconds=0),
    ],
    "push_subscriptions": [  # devices with editor notifications on (lib/push.py)
        IndexModel([("endpoint", ASCENDING)], name="endpoint", unique=True),
        IndexModel([("user_id", ASCENDING)], name="user_id"),
    ],
    "review_links": [  # Approve and Reject links in the review email (lib/approval.py)
        IndexModel([("token_hash", ASCENDING)], name="token_hash", unique=True),
        IndexModel([("user_id", ASCENDING)], name="user_id"),
        IndexModel([("expires_at", ASCENDING)], name="expires", expireAfterSeconds=0),
    ],
    "oauth_states": [
        IndexModel([("state", ASCENDING)], name="state", unique=True),
        IndexModel([("expires_at", ASCENDING)], name="expires", expireAfterSeconds=0),
    ],
    "auth_hits": [
        IndexModel([("id", ASCENDING)], name="id", unique=True),
        IndexModel([("expires_at", ASCENDING)], name="expires", expireAfterSeconds=0),
    ],
    "saved_views": [
        IndexModel([("id", ASCENDING)], name="id", unique=True),
        IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)], name="user_created"),
    ],
    "saved_findings": [  # F15.1
        IndexModel([("user_id", ASCENDING), ("finding_id", ASCENDING)], name="user_finding", unique=True),
        IndexModel([("user_id", ASCENDING), ("saved_at", DESCENDING)], name="user_saved"),
    ],
    "subscriptions": [
        IndexModel([("subscription_id", ASCENDING)], name="subscription_id", unique=True),
        IndexModel([("user_id", ASCENDING)], name="user_id"),
    ],
    "config": [IndexModel([("id", ASCENDING)], name="id", unique=True)],
    "webhook_events": [IndexModel([("event_id", ASCENDING)], name="event_id", unique=True)],
    "cron_runs": [IndexModel([("run_id", ASCENDING)], name="run_id", unique=True)],
}


async def ensure_indexes() -> None:
    for collection, models in INDEXES.items():
        for model in models:  # one at a time so a bad spec skips only itself
            try:
                await db[collection].create_indexes([model])
            except Exception as exc:  # never block boot on an index; the log line names what to fix
                logger.error("ensure_indexes(%s.%s): %s", collection, model.document["name"], exc)
