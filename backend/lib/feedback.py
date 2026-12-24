"""The "useful" vote (F10.1) and product events (F10.2).

Votes: one yes-or-no per person per finding, which they can change. A vote from the daily email carries a
signature made with the person's unsubscribe token, so the link works without a sign-in but only for them. The
email link opens a page that asks to confirm, so mail scanners that open every link never vote.

Events: a fixed list of names. Without analytics consent an event is a bare count: name, time and page, with
nothing that identifies the browser or person. With consent it also carries a random browser id and, when
signed in, the account id, so weekly readers and return rates can be counted. Paths are stored without their
query string, so search text and email addresses never reach the events (F10.2b).
"""
import hashlib
import hmac
import re
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator
from pymongo.errors import DuplicateKeyError

from lib.db import db
from models.schemas import utcnow

EventName = Literal["page_viewed", "sign_up_started", "account_confirmed", "preferences_saved", "finding_clicked",
                    "vote", "unsubscribe", "prd_exported"]
KEEP_DAYS = 395  # events are deleted after about 13 months: enough for a year-on-year comparison
PATH_OK = re.compile(r"^/[A-Za-z0-9/_-]{0,150}$")
ID_OK = re.compile(r"^[A-Za-z0-9-]{1,64}$")


class EventIn(BaseModel):
    name: EventName
    path: Optional[str] = Field(None, max_length=2000)
    finding_id: Optional[str] = Field(None, max_length=64)
    useful: Optional[bool] = None
    visitor: Optional[str] = Field(None, max_length=64)  # a random id kept in the browser, only with consent
    consent: bool = False

    @field_validator("path")
    @classmethod
    def _path_only(cls, v: Optional[str]) -> Optional[str]:
        """Keep the page's path, never its query string or fragment; anything unexpected becomes "other"."""
        if v is None:
            return None
        v = re.split(r"[?#]", v, maxsplit=1)[0]
        return v if PATH_OK.match(v) else "other"

    @field_validator("finding_id", "visitor")
    @classmethod
    def _id_only(cls, v: Optional[str]) -> Optional[str]:
        return v if v is None or ID_OK.match(v) else None


def event_doc(event: EventIn, user_id: str | None) -> dict:
    doc = {"name": event.name, "at": utcnow(), "path": event.path}
    if event.finding_id:
        doc["finding_id"] = event.finding_id
    if event.name == "vote" and event.useful is not None:
        doc["useful"] = event.useful
    if event.consent:
        if event.visitor:
            doc["visitor"] = event.visitor
        if user_id:
            doc["user_id"] = user_id
    return doc


# ---------- votes ----------

def vote_signature(member: dict, finding_id: str) -> str:
    """Proves an email vote link was made for this person and finding. Keyed with their unsubscribe token, so
    deleting the account or a new token voids old links."""
    key = (member.get("unsub_token") or "").encode()
    return hmac.new(key, f"vote:{member['user_id']}:{finding_id}".encode(), hashlib.sha256).hexdigest()[:32]


def signature_matches(member: dict, finding_id: str, signature: str) -> bool:
    return bool(member.get("unsub_token")) and hmac.compare_digest(vote_signature(member, finding_id), signature or "")


def vote_link(base: str, member: dict, finding_id: str, useful: bool) -> str | None:
    if not member.get("user_id") or not member.get("unsub_token"):
        return None
    return (f"{base}/vote?f={finding_id}&u={member['user_id']}&v={'yes' if useful else 'no'}"
            f"&s={vote_signature(member, finding_id)}")


async def cast_vote(user_id: str, finding_id: str, useful: bool, source: Literal["page", "email"]) -> None:
    now = utcnow()
    key = {"user_id": user_id, "finding_id": finding_id}
    change = {"$set": {"useful": useful, "at": now, "source": source}, "$setOnInsert": {"first_at": now}}
    try:
        await db.votes.update_one(key, change, upsert=True)
    except DuplicateKeyError:  # two first votes at once: the other one made the row, so update it
        await db.votes.update_one(key, {"$set": change["$set"]})


async def current_vote(user_id: str, finding_id: str) -> Optional[bool]:
    doc = await db.votes.find_one({"user_id": user_id, "finding_id": finding_id}, {"_id": 0, "useful": 1})
    return None if doc is None else bool(doc["useful"])
