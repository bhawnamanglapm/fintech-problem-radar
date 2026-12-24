import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request

from emailer import EMAIL_FROM_NAME, send_email
from lib.db import db
from lib.digest import render_welcome
from routers.admin import app_base

logger = logging.getLogger(__name__)
from lib.members import current_member, has_pro_access, pro_gate_on, require_pro
from models.schemas import Me, Prefs, SavedView, SavedViewIn, UnsubscribeIn

router = APIRouter()


def to_me(member: dict) -> Me:
    sub = member.get("subscription") or {}
    return Me(user_id=member["user_id"], email=member.get("email", ""), role=member["role"],
              is_pro=has_pro_access(member), pro_gate=pro_gate_on(), plan=sub.get("plan"), subscription_status=sub.get("status"),
              prefs=Prefs(**(member.get("prefs") or {})))


async def _send_welcome(member: dict, base: str) -> None:
    try:
        await send_email(to=[member["email"]], subject=f"Welcome to {EMAIL_FROM_NAME}",
                         html=render_welcome(member, base), idempotency_key=f"welcome-{member['user_id']}")
    except (HTTPException, ValueError) as exc:
        logger.warning("Welcome email not sent: %s", getattr(exc, "detail", exc))


@router.get("/me", response_model=Me)
async def me(request: Request, background: BackgroundTasks, member: dict = Depends(current_member)):
    # Welcome email exactly once per account: the atomic flag flip decides who sends it.
    if member.get("email") and not member.get("welcome_sent"):
        res = await db.users.update_one({"user_id": member["user_id"], "welcome_sent": {"$ne": True}},
                                        {"$set": {"welcome_sent": True}})
        if res.modified_count:
            background.add_task(_send_welcome, member, app_base(request))
    return to_me(member)


@router.put("/me/prefs", response_model=Me)
async def update_prefs(prefs: Prefs, member: dict = Depends(current_member)):
    """Anyone signed in chooses their categories and markets (F7.2b); more than one email a day is Pro."""
    if not prefs.categories:
        raise HTTPException(422, "Pick at least one category")
    if not prefs.markets:
        raise HTTPException(422, "Pick at least one market")
    if not has_pro_access(member) and prefs.digest_per_day != 1:
        raise HTTPException(402, "More than one email a day is a Pro feature")
    await db.users.update_one({"user_id": member["user_id"]}, {"$set": {"prefs": prefs.model_dump()}})
    return to_me({**member, "prefs": prefs.model_dump()})


@router.post("/unsubscribe")
async def unsubscribe(body: UnsubscribeIn):
    res = await db.users.update_one({"unsub_token": body.token}, {"$set": {"prefs.email_on": False}})
    if not res.matched_count:
        raise HTTPException(404, "This unsubscribe link is not valid")
    return {"ok": True}


@router.get("/views", response_model=list[SavedView])
async def list_views(member: dict = Depends(require_pro)):
    docs = await db.saved_views.find({"user_id": member["user_id"]}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return [SavedView(**d) for d in docs]


@router.post("/views", response_model=SavedView)
async def create_view(body: SavedViewIn, member: dict = Depends(require_pro)):
    if await db.saved_views.count_documents({"user_id": member["user_id"]}) >= 30:
        raise HTTPException(400, "You can keep up to 30 saved views")
    view = SavedView(user_id=member["user_id"], name=body.name.strip(), filters=body.filters)
    await db.saved_views.insert_one(view.model_dump())
    return view


@router.delete("/views/{view_id}")
async def delete_view(view_id: str, member: dict = Depends(require_pro)):
    res = await db.saved_views.delete_one({"id": view_id, "user_id": member["user_id"]})
    if not res.deleted_count:
        raise HTTPException(404, "Not found")
    return {"ok": True}
