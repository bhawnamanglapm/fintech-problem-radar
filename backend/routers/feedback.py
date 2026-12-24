"""Was this useful? (F10.1) and product events (F10.2). See lib/feedback.py for the rules."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from lib import auth
from lib.db import db
from lib.feedback import EventIn, cast_vote, current_vote, event_doc, signature_matches
from lib.members import board_access, current_member
from routers.findings import public_query

router = APIRouter()


class VoteIn(BaseModel):
    useful: bool


class VoteOut(BaseModel):
    useful: Optional[bool] = None


class EmailVoteIn(BaseModel):
    f: str = Field(min_length=1, max_length=64)
    u: str = Field(min_length=1, max_length=64)
    s: str = Field(min_length=1, max_length=64)
    useful: bool


class EmailVoteOut(BaseModel):
    title: str
    useful: Optional[bool] = None


async def _live_finding(finding_id: str) -> dict:
    doc = await db.findings.find_one({"id": finding_id, **public_query(False)}, {"_id": 0, "id": 1, "title": 1})
    if not doc:
        raise HTTPException(404, "Finding not found")
    return doc


@router.get("/findings/{finding_id}/vote", response_model=VoteOut)
async def my_vote(finding_id: str, member: dict = Depends(current_member)):
    return VoteOut(useful=await current_vote(member["user_id"], finding_id))


VOTES_PER_HOUR = 120        # per account (F11.3a)
EMAIL_VOTES_PER_HOUR = 120  # vote pages opened and confirmed from one address; one vote is two requests


@router.put("/findings/{finding_id}/vote", response_model=VoteOut)
async def vote(finding_id: str, body: VoteIn, request: Request, member: dict = Depends(current_member),
               _: None = Depends(board_access)):
    """One vote per person per finding; voting again changes it (F10.1a). Live published findings only."""
    auth.check_origin(request)
    await auth.rate_limit(f"vote-user:{member['user_id']}", VOTES_PER_HOUR, 3600)
    await _live_finding(finding_id)
    await cast_vote(member["user_id"], finding_id, body.useful, "page")
    return VoteOut(useful=body.useful)


@router.delete("/findings/{finding_id}/vote", response_model=VoteOut)
async def clear_vote(finding_id: str, request: Request, member: dict = Depends(current_member)):
    auth.check_origin(request)
    await auth.rate_limit(f"vote-user:{member['user_id']}", VOTES_PER_HOUR, 3600)
    await db.votes.delete_one({"user_id": member["user_id"], "finding_id": finding_id})
    return VoteOut(useful=None)


async def _email_voter(request: Request, f: str, u: str, s: str) -> dict:
    await auth.rate_limit(f"email-vote-ip:{auth.client_ip(request)}", EMAIL_VOTES_PER_HOUR, 3600)
    member = await db.users.find_one({"user_id": u}, {"_id": 0, "user_id": 1, "unsub_token": 1})
    if not member or not signature_matches(member, f, s):
        raise HTTPException(404, "This vote link is not valid")
    return member


@router.get("/votes/email", response_model=EmailVoteOut)
async def email_vote_page(request: Request, f: str = Query(max_length=64), u: str = Query(max_length=64),
                          s: str = Query(max_length=64)):
    """What the confirm page shows for a vote link from the daily email (F10.1c). Opening it records nothing."""
    member = await _email_voter(request, f, u, s)
    finding = await _live_finding(f)
    return EmailVoteOut(title=finding["title"], useful=await current_vote(member["user_id"], f))


@router.post("/votes/email", response_model=EmailVoteOut)
async def email_vote(body: EmailVoteIn, request: Request):
    """The person pressed Confirm on the vote page: no sign-in needed, the link's signature proves who."""
    auth.check_origin(request)
    member = await _email_voter(request, body.f, body.u, body.s)
    finding = await _live_finding(body.f)
    await cast_vote(member["user_id"], body.f, body.useful, "email")
    return EmailVoteOut(title=finding["title"], useful=body.useful)


@router.post("/events", status_code=204)
async def record_event(event: EventIn, request: Request):
    """One product event from the site (F10.2). The account is attached only when the browser says the person
    allowed analytics; without that the event can't be tied to anyone."""
    auth.check_origin(request)
    await auth.rate_limit(f"events-ip:{auth.client_ip(request)}", 600, 3600)
    user_id = await auth.session_user_id(request) if event.consent else None
    await db.events.insert_one(event_doc(event, user_id))
