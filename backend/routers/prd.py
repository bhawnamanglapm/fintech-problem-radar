"""PRD drafts (F14.1): GET a published finding as a starting PRD in Markdown, for the copy and download buttons on
the finding page. The same access rules as the finding pages: demo drafts are open to everyone, live drafts follow
the board's rules (board_access). Nothing is saved and no AI call is made: lib/prd.py builds the draft from the
finding's saved fields."""
from fastapi import APIRouter, Depends, HTTPException

from lib import prd, problems
from lib.auth import app_url
from lib.db import db
from lib.members import board_access
from models.schemas import FindingPublic, PrdDraft, utcnow
from routers.findings import public_query

router = APIRouter()


async def _draft(finding_id: str, is_demo: bool) -> PrdDraft:
    doc = await db.findings.find_one({"id": finding_id, **public_query(is_demo)}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Finding not found")
    return prd.build(FindingPublic(**doc), await problems.seen_before(doc), app_url(), utcnow().date())


@router.get("/demo/findings/{finding_id}/prd", response_model=PrdDraft)
async def demo_prd(finding_id: str):
    return await _draft(finding_id, True)


@router.get("/findings/{finding_id}/prd", response_model=PrdDraft)
async def live_prd(finding_id: str, _: None = Depends(board_access)):
    return await _draft(finding_id, False)
