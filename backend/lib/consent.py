"""Consent to the daily email (F9.1, F9.2b).

Nobody gets the daily email until they tick an unticked box. Each choice is saved on the member as
`email_consent` (the latest) and appended to `consent_log` (the history): given or withdrawn, when, the wording
version they saw and where they made the choice. The page shows CONSENT_TEXT from the API, so what is recorded is
what was on screen. Change CONSENT_TEXT -> change CONSENT_VERSION, and the box asks again before email turns on.
"""
from typing import Literal

from lib.db import db
from models.schemas import utcnow

CONSENT_VERSION = "2026-12-24"
CONSENT_TEXT = ("Send me the daily email from Fintech Problem Radar: up to 8 new fintech problems a day in the markets "
                "and categories I choose. I can stop it in one click from any email.")

ConsentSource = Literal["first screen", "account page", "unsubscribe link", "one-click unsubscribe"]
LOG_KEEP = 50  # newest choices kept per member


def consent_given(member: dict) -> bool:
    return bool((member.get("email_consent") or {}).get("given"))


def email_on(member: dict) -> bool:
    """Whether this member gets the daily email: switched on, and with consent on record. An account made before
    F9.1 had email on by default and no consent, so it counts as off until the person ticks the box."""
    return bool((member.get("prefs") or {}).get("email_on")) and consent_given(member)


def entry(given: bool, source: ConsentSource, version: str | None = None) -> dict:
    return {"given": given, "at": utcnow(), "source": source, "version": version or CONSENT_VERSION}


def record_change(choice: dict, **also_set) -> dict:
    """The update that saves a choice as the latest and adds it to the history, plus any other fields to set."""
    return {"$set": {"email_consent": choice, **also_set},
            "$push": {"consent_log": {"$each": [choice], "$slice": -LOG_KEEP}}}


async def withdraw_by_token(token: str, source: ConsentSource) -> bool:
    """Unsubscribe from a link in an email, with no sign-in (F9.2). Returns False for an unknown token. Clicking
    again changes nothing and adds nothing to the history."""
    if await db.users.count_documents({"unsub_token": token}, limit=1) == 0:
        return False
    await db.users.update_one({"unsub_token": token, "email_consent.given": True},
                              record_change(entry(False, source), **{"prefs.email_on": False}))
    await db.users.update_one({"unsub_token": token}, {"$set": {"prefs.email_on": False}})
    return True
