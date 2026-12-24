import json
import logging
import os

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, Response
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from emailer import EMAIL_FROM_NAME, send_email
from lib import auth
from lib.account_data import delete_member, plan_can_renew
from lib.consent import (CONSENT_TEXT, CONSENT_VERSION, consent_given, email_on, entry, record_change,
                         withdraw_by_token)
from lib.db import db
from lib.digest import render_welcome
from lib.email_events import block_addresses, block_reason, signature_ok
from lib.members import current_member, has_pro_access, pro_ends_at, pro_gate_on, require_pro
from models.schemas import (AlertsOff, DeleteAccountIn, EmailConsent, FindingPublic, Me, Prefs, PrefsIn, SavedItem,
                            SavedList, SavedState, SavedView, SavedViewIn, UnsubscribeIn, ViewAlertIn, utcnow)
from routers.admin import app_base

logger = logging.getLogger(__name__)

router = APIRouter()


def to_me(member: dict) -> Me:
    sub = member.get("subscription") or {}
    consent = member.get("email_consent")
    return Me(user_id=member["user_id"], email=member.get("email", ""), role=member["role"],
              is_pro=has_pro_access(member), pro_gate=pro_gate_on(), plan=sub.get("plan"), subscription_status=sub.get("status"),
              pro_ends_at=pro_ends_at(member),
              prefs=Prefs(**{**(member.get("prefs") or {}), "email_on": email_on(member)}),
              email_blocked=(member.get("email_blocked") or {}).get("reason"),
              email_consent=EmailConsent(**consent) if consent else None,
              consent_text=CONSENT_TEXT, consent_version=CONSENT_VERSION)


async def _send_welcome(member: dict, base: str) -> None:
    try:
        await send_email(to=[member["email"]], subject=f"Welcome to {EMAIL_FROM_NAME}",
                         html=render_welcome(member, base), idempotency_key=f"welcome-{member['user_id']}")
    except (HTTPException, ValueError) as exc:
        logger.warning("Welcome email not sent: %s", getattr(exc, "detail", exc))


@router.get("/me", response_model=Me)
async def me(member: dict = Depends(current_member)):
    return to_me(member)


@router.put("/me/prefs", response_model=Me)
async def update_prefs(prefs: PrefsIn, member: dict = Depends(current_member), request: Request = None,
                       background: BackgroundTasks = None):
    """Anyone signed in chooses their categories and markets (F7.2b) and whether they get the daily email (F8).
    Email turns on only with the consent box ticked (F9.1): the request carries the wording version the page
    showed, and the choice is recorded with the time and the screen it was made on."""
    if not isinstance(prefs, PrefsIn):  # called from code with plain Prefs
        prefs = PrefsIn(**prefs.model_dump())
    if not prefs.categories:
        raise HTTPException(422, "Pick at least one category")
    if not prefs.markets:
        raise HTTPException(422, "Pick at least one market")
    stored = Prefs(**prefs.model_dump(include=set(Prefs.model_fields))).model_dump()
    choice = None
    if prefs.email_on and not email_on(member):
        if not prefs.consent_version:
            raise HTTPException(422, "Tick the box to agree to the daily email")
        if prefs.consent_version != CONSENT_VERSION:
            raise HTTPException(409, "The wording next to the email box has changed. Reload the page and tick it again.")
        choice = entry(True, prefs.consent_source, prefs.consent_version)
    elif not prefs.email_on and consent_given(member):
        choice = entry(False, prefs.consent_source)  # withdrawn (F9.2b)
    elif not prefs.email_on and member.get("email_consent") is None and prefs.consent_source == "first screen":
        choice = entry(False, "first screen")  # "no thanks": saved, so the first screen stops asking
    change = record_change(choice, prefs=stored) if choice else {"$set": {"prefs": stored}}
    member = {**member, "prefs": stored, **({"email_consent": choice} if choice else {})}
    if prefs.email_on:  # turning email back on after a bounce is the person's choice (F8.3b)
        change["$unset"] = {"email_blocked": ""}
        member.pop("email_blocked", None)
    await db.users.update_one({"user_id": member["user_id"]}, change)
    if choice and choice["given"] and member.get("email") and background is not None and request is not None:
        # The welcome email confirms the choice, once per account: the atomic flag flip decides who sends it.
        res = await db.users.update_one({"user_id": member["user_id"], "welcome_sent": {"$ne": True}},
                                        {"$set": {"welcome_sent": True}})
        if res.modified_count:
            background.add_task(_send_welcome, member, app_base(request))
    return to_me(member)


@router.post("/me/delete")
async def delete_account(body: DeleteAccountIn, request: Request, response: Response,
                         member: dict = Depends(current_member)):
    """Delete the signed-in account and everything stored about the person (F9.3), and sign them out
    everywhere. They type their email address to confirm."""
    auth.check_origin(request)
    if auth.normalise_email(body.confirm_email) != (member.get("email") or ""):
        raise HTTPException(422, "Type your email address exactly as it is shown to confirm")
    if plan_can_renew(member):
        raise HTTPException(409, "Cancel your Pro plan first, so it can't renew, then delete the account")
    counts = await delete_member(member)
    await auth.end_session(request, response)  # the session row is already gone; this clears the cookie
    logger.info("Account deleted: %s", counts)
    return {"ok": True}


UNSUBSCRIBES_PER_HOUR = 30   # from the unsubscribe page, per address (F11.3a)
ONE_CLICKS_PER_HOUR = 300    # mail providers send one-click unsubscribes from shared servers, so this is higher


@router.post("/unsubscribe")
async def unsubscribe(body: UnsubscribeIn, request: Request):
    await auth.rate_limit(f"unsub-ip:{auth.client_ip(request)}", UNSUBSCRIBES_PER_HOUR, 3600)
    if not await withdraw_by_token(body.token, "unsubscribe link"):
        raise HTTPException(404, "This unsubscribe link is not valid")
    return {"ok": True}


@router.post("/unsubscribe/one-click")
async def unsubscribe_one_click(request: Request, token: str = Query(min_length=8)):
    """The List-Unsubscribe-Post target (RFC 8058, F8.3c): Gmail and others post here, with no cookie, when the
    person presses their own Unsubscribe button. The token is in the address the header gives."""
    await auth.rate_limit(f"one-click-ip:{auth.client_ip(request)}", ONE_CLICKS_PER_HOUR, 3600)
    if not await withdraw_by_token(token, "one-click unsubscribe"):
        raise HTTPException(404, "This unsubscribe link is not valid")
    return {"ok": True}


@router.post("/webhooks/resend")
async def resend_webhook(request: Request):
    """Delivery events from Resend (F8.3b). A permanent bounce or a spam complaint stops email to that address.
    Needs RESEND_WEBHOOK_SECRET, the signing secret Resend shows for the webhook."""
    secret = os.environ.get("RESEND_WEBHOOK_SECRET", "").strip()
    if not secret:
        raise HTTPException(503, "Email events are not set up")
    body = await request.body()
    h = request.headers
    if not signature_ok(secret, h.get("svix-id", ""), h.get("svix-timestamp", ""), h.get("svix-signature", ""), body):
        raise HTTPException(401, "Bad signature")
    try:
        await db.email_events.insert_one({"id": h["svix-id"], "at": utcnow()})
    except DuplicateKeyError:
        return {"ok": True, "duplicate": True}  # Resend retries until it gets a 2xx; handle each event once
    try:
        event = json.loads(body)
    except ValueError:
        raise HTTPException(400, "Invalid body") from None
    if not isinstance(event, dict):
        raise HTTPException(400, "Invalid body")
    reason = block_reason(event)
    if reason is None:
        return {"ok": True, "ignored": str(event.get("type", ""))}
    stopped = await block_addresses((event.get("data") or {}).get("to") or [], reason)
    return {"ok": True, "stopped": stopped}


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


# ---------- alerts on saved views (F15.2) ----------
# An alert puts new published findings that match the view into the person's daily email (lib/digest.py), within
# its 8 places, so an alert never sends an email of its own.

@router.post("/views/alerts/off", response_model=AlertsOff)
async def all_alerts_off(member: dict = Depends(current_member)):
    """The off switch (F15.2c): every alert off at once. Open to any signed-in person, so someone whose Pro plan
    ended can still turn off what they set up."""
    res = await db.saved_views.update_many({"user_id": member["user_id"], "alert": True}, {"$set": {"alert": False}})
    return AlertsOff(turned_off=res.modified_count)


@router.put("/views/{view_id}/alert", response_model=SavedView)
async def set_view_alert(view_id: str, body: ViewAlertIn, member: dict = Depends(current_member)):
    if body.alert and not has_pro_access(member):  # turning one on needs the saved views feature; off never does
        raise HTTPException(402, "Pro membership required")
    doc = await db.saved_views.find_one_and_update({"id": view_id, "user_id": member["user_id"]},
                                                   {"$set": {"alert": body.alert}}, projection={"_id": 0},
                                                   return_document=ReturnDocument.AFTER)
    if doc is None:
        raise HTTPException(404, "Not found")
    return SavedView(**doc)


# ---------- saved findings (F15.1) ----------

SAVED_MAX = 500


async def _savable(finding_id: str, member: dict) -> dict:
    """A published finding this person may open: any demo finding, and live ones while they can see the board."""
    doc = await db.findings.find_one({"id": finding_id, "status": "published"}, {"_id": 0})
    if doc is None:
        raise HTTPException(404, "Finding not found")
    if not doc.get("is_demo") and not has_pro_access(member):
        raise HTTPException(402, "Pro membership required")
    return doc


@router.get("/saved", response_model=SavedList)
async def list_saved(member: dict = Depends(current_member)):
    """This person's saved findings, the most recently saved first. A finding that was withdrawn, or is on the live
    board while that is Pro-only and they are not Pro, is counted in `unavailable` and not shown."""
    rows = await db.saved_findings.find({"user_id": member["user_id"]}, {"_id": 0}) \
        .sort("saved_at", -1).to_list(SAVED_MAX)
    docs = {d["id"]: d async for d in db.findings.find(
        {"id": {"$in": [r["finding_id"] for r in rows]}, "status": "published"}, {"_id": 0})}
    live_ok = has_pro_access(member)
    items = [SavedItem(finding=FindingPublic(**docs[r["finding_id"]]), saved_at=r["saved_at"]) for r in rows
             if r["finding_id"] in docs and (docs[r["finding_id"]].get("is_demo") or live_ok)]
    return SavedList(items=items, unavailable=len(rows) - len(items))


@router.post("/saved/clear-withdrawn")
async def clear_withdrawn(member: dict = Depends(current_member)):
    """Remove saved findings that are no longer published (withdrawn by an editor, or gone). Ones hidden only by the
    Pro gate stay: they come back when the person has Pro."""
    uid = member["user_id"]
    ids = await db.saved_findings.distinct("finding_id", {"user_id": uid})
    published = await db.findings.distinct("id", {"id": {"$in": ids}, "status": "published"})
    res = await db.saved_findings.delete_many({"user_id": uid, "finding_id": {"$nin": published}})
    return {"removed": res.deleted_count}


@router.get("/saved/{finding_id}", response_model=SavedState)
async def saved_state(finding_id: str, member: dict = Depends(current_member)):
    row = await db.saved_findings.find_one({"user_id": member["user_id"], "finding_id": finding_id}, {"_id": 1})
    return SavedState(finding_id=finding_id, saved=row is not None)


@router.put("/saved/{finding_id}", response_model=SavedState)
async def save_finding(finding_id: str, member: dict = Depends(current_member)):
    await _savable(finding_id, member)
    uid = member["user_id"]
    if await db.saved_findings.find_one({"user_id": uid, "finding_id": finding_id}, {"_id": 1}) is None:
        if await db.saved_findings.count_documents({"user_id": uid}) >= SAVED_MAX:
            raise HTTPException(400, f"You can keep up to {SAVED_MAX} saved findings. Remove some first.")
        try:
            await db.saved_findings.insert_one({"user_id": uid, "finding_id": finding_id, "saved_at": utcnow()})
        except DuplicateKeyError:  # saved twice at once: one row is enough
            pass
    return SavedState(finding_id=finding_id, saved=True)


@router.delete("/saved/{finding_id}", response_model=SavedState)
async def remove_saved(finding_id: str, member: dict = Depends(current_member)):
    """Removing works for any saved finding, even one that is no longer published, and twice is fine."""
    await db.saved_findings.delete_one({"user_id": member["user_id"], "finding_id": finding_id})
    return SavedState(finding_id=finding_id, saved=False)
