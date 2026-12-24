"""Editor review (F5.2): the queue of findings waiting for a person, and the actions that change a finding's
status or text. Admins only. Every change is recorded in finding_reviews: who, what, when and why.

Allowed moves:
    approve   pending, rejected or withdrawn -> published   (market, confidence and buyer must be filled)
    reject    pending -> rejected                            (reason required)
    withdraw  published -> withdrawn                         (reason required)
    edit      any status, unchanged                          (reason required; a finding that has been public
                                                              also needs a public correction note, F5.4a)

Each move only applies if the finding still has the status the editor saw, so two editors can't overwrite
each other: the second gets 409 and reloads."""
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field, ValidationError

from lib import auth
from lib import push
from lib.approval import link_holder
from lib.db import db
from lib.dedupe import clean_url
from lib.members import require_role
from models.schemas import (BulkReviewIn, ErrorReport, Finding, FindingEdit, ReportItem, ResolveIn, ReviewDetail, ReviewEntry,
                            ReviewIn, ReviewItem, ReviewQueue, SourceReview, Status, utcnow)

router = APIRouter()
STATUSES: tuple[str, ...] = ("pending", "published", "rejected", "withdrawn")
MOVES: dict[str, tuple[tuple[str, ...], str]] = {
    "approve": (("pending", "rejected", "withdrawn"), "published"),
    "reject": (("pending",), "rejected"),
    "withdraw": (("published",), "withdrawn"),
}
REQUIRED_TO_PUBLISH = ("market", "confidence", "buyer")
# The fields an edit can change. Only these are compared, so stored check results are never reported as changes.
EDITABLE = tuple(f for f in FindingEdit.model_fields if f not in ("reason", "clear_key_date", "correction"))
MIN_REASON = 3
MIN_CORRECTION = 10


def _who(admin: dict) -> str:
    return admin.get("email") or admin["user_id"]


async def _load(finding_id: str) -> dict:
    doc = await db.findings.find_one({"id": finding_id}, {"_id": 0})
    if doc is None:
        raise HTTPException(404, "Finding not found")
    return doc


async def _record(entry: ReviewEntry) -> None:
    await db.finding_reviews.insert_one(entry.model_dump())


async def _apply(finding_id: str, seen_status: str, changes: dict) -> dict:
    """Write the change only if nobody changed the finding's status meanwhile."""
    result = await db.findings.update_one({"id": finding_id, "status": seen_status}, {"$set": changes})
    if result.matched_count == 0:
        raise HTTPException(409, "This finding was changed by someone else; reload it")
    return await _load(finding_id)


@router.get("/admin/review", response_model=ReviewQueue)
async def review_queue(status: str = Query("pending", pattern="^(pending|published|rejected|withdrawn)$"),
                       admin: dict = Depends(require_role("admin"))):
    """Live findings with one status (pending by default: the editor's queue), newest first, with the check
    results and reasons; plus how many findings have each status."""
    docs = await db.findings.find({"is_demo": False, "status": status}, {"_id": 0}) \
        .sort("found_at", -1).limit(200).to_list(200)
    counts = {s: 0 for s in STATUSES}
    async for row in db.findings.aggregate([{"$match": {"is_demo": False}},
                                            {"$group": {"_id": "$status", "n": {"$sum": 1}}}]):
        if row["_id"] in counts:
            counts[row["_id"]] = row["n"]
    return ReviewQueue(items=[ReviewItem(**d) for d in docs], counts=counts)


@router.get("/admin/review/count")
async def review_count(admin: dict = Depends(require_role("admin"))):
    """How many live findings wait for an editor, and open error reports (for the admin menu, F5.3d)."""
    return {"pending": await db.findings.count_documents({"is_demo": False, "status": "pending"}),
            "reports": await db.error_reports.count_documents({"status": "open"})}


@router.get("/admin/findings/{finding_id}", response_model=ReviewDetail)
async def review_detail(finding_id: str, admin: dict = Depends(require_role("admin"))):
    doc = await _load(finding_id)
    history = await db.finding_reviews.find({"finding_id": finding_id}, {"_id": 0}).sort("at", -1).to_list(500)
    reports = await db.error_reports.find({"finding_id": finding_id}, {"_id": 0}).sort("at", -1).to_list(200)
    return ReviewDetail(finding=ReviewItem(**doc), history=[ReviewEntry(**h) for h in history],
                        reports=[ErrorReport(**r) for r in reports])


async def _move(action: str, finding_id: str, body: ReviewIn, admin: dict,
                only_from: tuple[str, ...] | None = None) -> ReviewItem:
    allowed_from, to_status = MOVES[action]
    allowed_from = only_from or allowed_from
    doc = await _load(finding_id)
    current: Status = doc.get("status", "pending")
    if current not in allowed_from:
        raise HTTPException(409, f"Can't {action} a {current} finding")
    reason = body.reason.strip()
    if action in ("reject", "withdraw") and len(reason) < MIN_REASON:
        raise HTTPException(422, f"Give a reason to {action} a finding")
    changes: dict = {"status": to_status, "reviewed_by": _who(admin), "review_reason": reason or None}
    if action == "approve":
        missing = [f for f in REQUIRED_TO_PUBLISH if not str(doc.get(f) or "").strip()]
        if missing:
            raise HTTPException(422, f"Fill in {', '.join(missing)} before publishing")
        changes["published_at"] = utcnow()
    updated = await _apply(finding_id, current, changes)
    await _record(ReviewEntry(finding_id=finding_id, action=action, by=_who(admin), reason=reason,
                              from_status=current, to_status=to_status))
    return ReviewItem(**updated)


@router.post("/admin/findings/{finding_id}/approve", response_model=ReviewItem)
async def approve(finding_id: str, body: ReviewIn, admin: dict = Depends(require_role("admin"))):
    return await _move("approve", finding_id, body, admin)


@router.post("/admin/findings/{finding_id}/reject", response_model=ReviewItem)
async def reject(finding_id: str, body: ReviewIn, admin: dict = Depends(require_role("admin"))):
    return await _move("reject", finding_id, body, admin)


@router.post("/admin/review/bulk")
async def bulk_review(body: BulkReviewIn, admin: dict = Depends(require_role("admin"))):
    """Approve or reject the ticked findings. Each follows the single-finding rules; one problem never stops the rest."""
    if body.action == "reject" and len(body.reason.strip()) < MIN_REASON:
        raise HTTPException(422, "Give a reason to reject findings")
    results = []
    for finding_id in dict.fromkeys(body.ids):
        try:
            done = await _move(body.action, finding_id, ReviewIn(reason=body.reason), admin, only_from=("pending",))
            results.append({"id": finding_id, "ok": True, "title": done.title, "detail": done.status})
        except HTTPException as exc:
            results.append({"id": finding_id, "ok": False, "title": None, "detail": str(exc.detail)})
    return {"results": results}


@router.post("/admin/findings/{finding_id}/withdraw", response_model=ReviewItem)
async def withdraw(finding_id: str, body: ReviewIn, admin: dict = Depends(require_role("admin"))):
    return await _move("withdraw", finding_id, body, admin)


# ---------- Approve and Reject links in the review email (lib/approval.py) ----------

REVIEW_LINKS_PER_HOUR = 120  # pages opened and confirmed from one address; one decision is two requests


class LinkIn(BaseModel):
    token: str = Field(min_length=20, max_length=100)


class LinkDecision(LinkIn):
    action: Literal["approve", "reject"]
    reason: str = Field("", max_length=1000)


class LinkFinding(BaseModel):
    """What the confirm page shows: enough to compare with the source."""
    title: str
    status: Status
    category: str
    severity: int
    market: Optional[str] = None
    summary: str = ""
    impact: str = ""
    product_idea: str = ""
    source_url: str = ""
    source_name: str = ""
    published_date: Optional[str] = None
    check_reasons: list[str] = []
    source_review: Optional[SourceReview] = None


async def _from_link(request: Request, token: str) -> tuple[str, dict]:
    auth.check_origin(request)
    await auth.rate_limit(f"review-link-ip:{auth.client_ip(request)}", REVIEW_LINKS_PER_HOUR, 3600)
    held = await link_holder(token)
    if held is None:
        raise HTTPException(404, "This link has expired or isn't valid")
    return held


@router.post("/review-links/view", response_model=LinkFinding)
async def view_review_link(body: LinkIn, request: Request):
    """The finding a link is for. Opening it changes nothing."""
    finding_id, _ = await _from_link(request, body.token)
    return LinkFinding(**await _load(finding_id))


@router.post("/review-links/decide", response_model=LinkFinding)
async def decide_review_link(body: LinkDecision, request: Request):
    """The admin pressed Confirm: no sign-in needed, the token proves who. Only a pending finding can be decided."""
    finding_id, admin = await _from_link(request, body.token)
    reason = body.reason.strip() or f"{'Approved' if body.action == 'approve' else 'Rejected'} from the review email"
    done = await _move(body.action, finding_id, ReviewIn(reason=reason), admin, only_from=("pending",))
    return LinkFinding(**done.model_dump())


# ---------- choices made by replying to Claude (apply-decisions.yml) ----------

BY_CLAUDE = {"user_id": "claude-app", "email": "reply in the Claude app"}  # who the review history names


class ClaudeEdit(BaseModel):
    source_url: str
    reason: str = Field(min_length=3, max_length=1000)
    changes: dict


class ClaudeReview(BaseModel):
    source_url: str
    review: SourceReview


async def _pending_by_url(url: str) -> dict | None:
    key = clean_url(url)
    return await db.findings.find_one({"is_demo": False, "status": "pending", "url_key": key}, {"_id": 0}) if key else None


async def apply_edits(edits: list[ClaudeEdit]) -> list[dict]:
    """Wording fixes the editor agreed to in the Claude app. Only findings nobody has published yet."""
    results = []
    for e in edits:
        row = {"source_url": e.source_url, "action": "edit"}
        doc = await _pending_by_url(e.source_url)
        if not doc:
            row["result"] = "skipped: not waiting for review"
        elif set(e.changes) - set(EDITABLE):
            row["result"] = "skipped: a field that can't be edited"
        else:
            row["title"] = doc["title"]
            try:
                await edit(doc["id"], FindingEdit(**e.changes, reason=e.reason), BY_CLAUDE)
                row["result"] = "edited"
            except ValidationError:
                row["result"] = "skipped: a value that isn't allowed"
            except HTTPException as exc:
                row["result"] = f"skipped: {exc.detail}"
        results.append(row)
    return results


async def apply_reviews(reviews: list[ClaudeReview]) -> list[dict]:
    """Claude's comparison with the source, stored on findings still waiting. It changes nothing a reader sees."""
    results = []
    for r in reviews:
        doc = await _pending_by_url(r.source_url)
        if doc:
            await db.findings.update_one({"id": doc["id"], "status": "pending"},
                                         {"$set": {"source_review": r.review.model_dump()}})
        results.append({"source_url": r.source_url, "action": "review",
                        "result": r.review.verdict if doc else "skipped: not waiting for review"})
    return results


async def apply_decisions(approve: list[str], reject: list[str]) -> list[dict]:
    """Approve or reject pending findings by their source page. One problem never stops the others."""
    results = []
    both = set(approve) & set(reject)
    for action, urls in (("approve", approve), ("reject", reject)):
        for url in urls:
            row = {"source_url": url, "action": action}
            key = clean_url(url)
            doc = await db.findings.find_one({"is_demo": False, "url_key": key}, {"_id": 0, "id": 1, "title": 1}) \
                if key else None
            if url in both:
                row["result"] = "skipped: both approved and rejected"
            elif not doc:
                row["result"] = "skipped: not on the site"
            else:
                row["title"] = doc["title"]
                try:
                    done = await _move(action, doc["id"], ReviewIn(reason=f"{action.capitalize()} in the Claude app"),
                                       BY_CLAUDE, only_from=("pending",))
                    row["result"] = done.status
                except HTTPException as exc:
                    row["result"] = f"skipped: {exc.detail}"
            results.append(row)
    return results


# ---------- phone notifications (lib/push.py) ----------

class PushKeys(BaseModel):
    p256dh: str = Field(min_length=80, max_length=100)
    auth: str = Field(min_length=16, max_length=40)


class PushIn(BaseModel):
    endpoint: str = Field(max_length=2000)
    keys: PushKeys


class PushOff(BaseModel):
    endpoint: str = Field(max_length=2000)


@router.get("/admin/push/key")
async def push_key(admin: dict = Depends(require_role("admin"))):
    key = push.public_key()
    if key is None:
        raise HTTPException(503, "Notifications need WEBHOOK_CRON_SECRET to be set")
    return {"key": key}


@router.post("/admin/push", status_code=204)
async def push_on(body: PushIn, request: Request, admin: dict = Depends(require_role("admin"))):
    auth.check_origin(request)
    if not push.service_ok(body.endpoint):
        raise HTTPException(422, "This browser's notification service isn't supported")
    if await db.push_subscriptions.count_documents({"user_id": admin["user_id"]}) >= push.DEVICES_PER_ADMIN:
        raise HTTPException(409, "Too many devices: turn notifications off on one first")
    await db.push_subscriptions.update_one(
        {"endpoint": body.endpoint},
        {"$set": {"user_id": admin["user_id"], "keys": body.keys.model_dump(), "at": utcnow()}}, upsert=True)


@router.post("/admin/push/off", status_code=204)
async def push_off(body: PushOff, request: Request, admin: dict = Depends(require_role("admin"))):
    auth.check_origin(request)
    await db.push_subscriptions.delete_one({"endpoint": body.endpoint, "user_id": admin["user_id"]})


@router.post("/admin/push/test")
async def push_test(request: Request, admin: dict = Depends(require_role("admin"))):
    auth.check_origin(request)
    await auth.rate_limit(f"push-test:{admin['user_id']}", 20, 3600)
    sent = await push.notify(admin["user_id"], {"title": "Notifications are on", "tag": "push-test",
                                                "body": "New findings will arrive like this one."}, auth.app_url())
    if not sent:
        raise HTTPException(502, "The test notification could not be sent")
    return {"sent": sent}


def _edited(doc: dict, body: FindingEdit) -> dict:
    """The finding's fields after the edit."""
    given = body.model_dump(exclude_unset=True, exclude={"reason", "clear_key_date", "correction"})
    if "existing_solutions" in given:
        given["existing_solutions"] = [s.model_dump() for s in body.existing_solutions or []]
    if "companies" in given:
        given["companies"] = [c.strip() for c in given["companies"] or [] if c and c.strip()]
    merged = {**doc, **given}
    if body.clear_key_date:
        merged["key_date"] = merged["key_date_label"] = None
    return merged


@router.patch("/admin/findings/{finding_id}", response_model=ReviewItem)
async def edit(finding_id: str, body: FindingEdit, admin: dict = Depends(require_role("admin"))):
    doc = await _load(finding_id)
    merged = _edited(doc, body)
    try:
        checked = Finding(**merged).model_dump()
    except ValidationError as exc:
        raise HTTPException(422, "; ".join(f"{'.'.join(map(str, e['loc'])) or 'finding'}: {e['msg']}"
                                           for e in exc.errors())) from exc
    changes = {k: [doc.get(k), checked[k]] for k in EDITABLE if doc.get(k) != checked[k]}
    if not changes:
        raise HTTPException(400, "Nothing changed")
    current: Status = doc.get("status", "pending")
    reason = body.reason.strip()
    write = {**{k: v[1] for k, v in changes.items()}, "reviewed_by": _who(admin)}
    if doc.get("published_at"):  # readers may have seen the old version: say publicly what changed (F5.4a)
        correction = (body.correction or "").strip()
        if len(correction) < MIN_CORRECTION:
            raise HTTPException(422, "This finding has been public: add a correction note saying what changed")
        write.update(correction_note=correction, corrected_at=utcnow())
        changes["correction_note"] = [doc.get("correction_note"), correction]
    updated = await _apply(finding_id, current, write)
    await _record(ReviewEntry(finding_id=finding_id, action="edit", by=_who(admin), reason=reason,
                              from_status=current, to_status=current, changes=changes))
    return ReviewItem(**updated)


# ---------- readers' error reports (F5.4c) ----------

@router.get("/admin/reports", response_model=list[ReportItem])
async def error_reports(status: str = Query("open", pattern="^(open|resolved)$"),
                        admin: dict = Depends(require_role("admin"))):
    docs = await db.error_reports.find({"status": status}, {"_id": 0}).sort("at", -1).limit(200).to_list(200)
    titles = {f["id"]: f["title"] async for f in db.findings.find(
        {"id": {"$in": [d["finding_id"] for d in docs]}}, {"_id": 0, "id": 1, "title": 1})}
    return [ReportItem(**d, finding_title=titles.get(d["finding_id"], "(finding deleted)")) for d in docs]


@router.post("/admin/reports/{report_id}/resolve", response_model=ErrorReport)
async def resolve_report(report_id: str, body: ResolveIn, admin: dict = Depends(require_role("admin"))):
    result = await db.error_reports.update_one(
        {"id": report_id, "status": "open"},
        {"$set": {"status": "resolved", "resolved_by": _who(admin), "resolved_note": body.note.strip() or None,
                  "resolved_at": utcnow()}})
    if result.matched_count == 0:
        if await db.error_reports.count_documents({"id": report_id}) == 0:
            raise HTTPException(404, "Report not found")
        raise HTTPException(409, "This report is already resolved")
    return ErrorReport(**await db.error_reports.find_one({"id": report_id}, {"_id": 0}))
