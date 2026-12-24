"""The admin metrics (F10.3): one number per week (Monday to Sunday, UTC) for each measure, with its definition.

Readers come from product events, which can be tied to a browser or account only when the person allowed
analytics (F10.2c). Readers and return rate therefore count only those people; page views count everyone.
Accounts, activation, useful votes and unsubscribes come from the app's own records, so they count everyone.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional

from pydantic import BaseModel

from lib.db import db

WITHDRAWN_BY = ["unsubscribe link", "one-click unsubscribe", "account page"]
ACTIVATION_DAYS = 7

DEFINITIONS = [
    ("readers", "Weekly active readers", "count",
     "People who opened any page of the site that week: browsers that allowed analytics, and accounts on them. "
     "Someone counted before and after signing in in the same week may count twice."),
    ("return_rate", "Return rate", "percent",
     "Of the weekly active readers of the week before, the share who were active again this week."),
    ("page_views", "Page views", "count", "Pages opened that week by anyone, with or without analytics consent."),
    ("new_accounts", "New accounts", "count", "Accounts created that week (deleted accounts are not counted)."),
    ("activation", "Activation", "percent",
     f"Of the accounts created that week, the share that turned the daily email on or voted on a finding within "
     f"{ACTIVATION_DAYS} days. Recent weeks rise as their {ACTIVATION_DAYS} days run out."),
    ("votes", "Useful votes", "count", "Votes on findings last cast or changed that week, on the site or from the email."),
    ("useful_rate", "Useful rate", "percent", "Of those votes, the share that said yes."),
    ("unsubscribes", "Unsubscribes", "count",
     "Times someone stopped the daily email that week: email link, one-click button or account page. Stops after "
     "a bounce or spam complaint are not counted."),
]


class MetricRow(BaseModel):
    key: str
    label: str
    unit: str
    definition: str
    values: list[Optional[float]]


class Metrics(BaseModel):
    weeks: list[str]  # the Monday each week starts on; the last is the current week, still running
    rows: list[MetricRow]
    accounts: int     # now
    subscribers: int  # now: daily email on, with consent


def week_start(t: datetime) -> datetime:
    d = t.astimezone(timezone.utc).date()
    monday = d - timedelta(days=d.weekday())
    return datetime(monday.year, monday.month, monday.day, tzinfo=timezone.utc)


def _week_of(t: datetime, starts: list[datetime]) -> Optional[int]:
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    for i in range(len(starts) - 1, -1, -1):
        if t >= starts[i]:
            return i if t < starts[i] + timedelta(days=7) else None
    return None


def _pct(part: int, whole: int) -> Optional[float]:
    return round(100 * part / whole, 1) if whole else None


async def compute(weeks: int = 8, now: datetime | None = None) -> Metrics:
    now = now or datetime.now(timezone.utc)
    first = week_start(now) - timedelta(weeks=weeks)  # one week more than shown: the return rate needs it
    starts = [first + timedelta(weeks=i) for i in range(weeks + 1)]
    end = starts[-1] + timedelta(days=7)
    n = weeks + 1

    readers: list[set[str]] = [set() for _ in range(n)]
    views = [0] * n
    async for e in db.events.find({"at": {"$gte": first, "$lt": end}}, {"_id": 0, "name": 1, "at": 1, "user_id": 1, "visitor": 1}):
        i = _week_of(e["at"], starts)
        if i is None:
            continue
        if e.get("name") == "page_viewed":
            views[i] += 1
        who = f"u:{e['user_id']}" if e.get("user_id") else (f"v:{e['visitor']}" if e.get("visitor") else None)
        if who:
            readers[i].add(who)

    new = [0] * n
    activated = [0] * n
    created: dict[str, tuple[int, datetime, list]] = {}
    async for u in db.users.find({"created_at": {"$gte": first, "$lt": end}}, {"_id": 0, "user_id": 1, "created_at": 1, "consent_log": 1}):
        i = _week_of(u["created_at"], starts)
        if i is not None:
            created[u["user_id"]] = (i, u["created_at"], u.get("consent_log") or [])
    first_votes: dict[str, datetime] = {}
    if created:
        async for v in db.votes.find({"user_id": {"$in": list(created)}}, {"_id": 0, "user_id": 1, "first_at": 1, "at": 1}):
            t = v.get("first_at") or v.get("at")
            if t and (v["user_id"] not in first_votes or t < first_votes[v["user_id"]]):
                first_votes[v["user_id"]] = t
    for uid, (i, at, log) in created.items():
        new[i] += 1
        by = at + timedelta(days=ACTIVATION_DAYS)
        times = [c["at"] for c in log if c.get("given") and c.get("at")]
        if uid in first_votes:
            times.append(first_votes[uid])
        if any(t <= by for t in times):
            activated[i] += 1

    votes = [0] * n
    yes = [0] * n
    async for v in db.votes.find({"at": {"$gte": first, "$lt": end}}, {"_id": 0, "at": 1, "useful": 1}):
        i = _week_of(v["at"], starts)
        if i is not None:
            votes[i] += 1
            yes[i] += 1 if v.get("useful") else 0

    unsubs = [0] * n
    async for row in db.users.aggregate([
        {"$match": {"consent_log.at": {"$gte": first, "$lt": end}}},
        {"$unwind": "$consent_log"},
        {"$match": {"consent_log.given": False, "consent_log.source": {"$in": WITHDRAWN_BY},
                    "consent_log.at": {"$gte": first, "$lt": end}}},
        {"$project": {"_id": 0, "at": "$consent_log.at"}},
    ]):
        i = _week_of(row["at"], starts)
        if i is not None:
            unsubs[i] += 1

    shown = range(1, n)
    values = {
        "readers": [len(readers[i]) for i in shown],
        "return_rate": [_pct(len(readers[i - 1] & readers[i]), len(readers[i - 1])) for i in shown],
        "page_views": [views[i] for i in shown],
        "new_accounts": [new[i] for i in shown],
        "activation": [_pct(activated[i], new[i]) for i in shown],
        "votes": [votes[i] for i in shown],
        "useful_rate": [_pct(yes[i], votes[i]) for i in shown],
        "unsubscribes": [unsubs[i] for i in shown],
    }
    return Metrics(
        weeks=[starts[i].date().isoformat() for i in shown],
        rows=[MetricRow(key=k, label=label, unit=unit, definition=d, values=values[k]) for k, label, unit, d in DEFINITIONS],
        accounts=await db.users.count_documents({}),
        subscribers=await db.users.count_documents({"prefs.email_on": True, "email_consent.given": True}),
    )
