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
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import ValidationError

from lib.db import db
from lib.members import require_role
from models.schemas import (ErrorReport, Finding, FindingEdit, ReportItem, ResolveIn, ReviewDetail, ReviewEntry,
                            ReviewIn, ReviewItem, ReviewQueue, Status, utcnow)

router = APIRouter()
STATUSES: tuple[str, ...] = ("pending", "published", "rejected", "withdrawn")
MOVES: dict[str, tuple[tuple[str, ...], str]] = {
    "approve": (("pending", "rejected", "withdrawn"), "published"),
    "reject": (("pending",), "rejected"),
    "withdraw": (("published",), "withdrawn"),
}
REQUIRED_TO_PUBLISH = ("market", "confidence", "buyer")
# The fields an edit can change; region follows market. Only these are compared, so stored check results are
# never reported as changes.
EDITABLE = (*[f for f in FindingEdit.model_fields if f not in ("reason", "clear_key_date", "correction")], "region")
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


async def _move(action: str, finding_id: str, body: ReviewIn, admin: dict) -> ReviewItem:
    allowed_from, to_status = MOVES[action]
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


@router.post("/admin/findings/{finding_id}/withdraw", response_model=ReviewItem)
async def withdraw(finding_id: str, body: ReviewIn, admin: dict = Depends(require_role("admin"))):
    return await _move("withdraw", finding_id, body, admin)


def _edited(doc: dict, body: FindingEdit) -> dict:
    """The finding's fields after the edit; region follows market, as the sweep does."""
    given = body.model_dump(exclude_unset=True, exclude={"reason", "clear_key_date", "correction"})
    if "existing_solutions" in given:
        given["existing_solutions"] = [s.model_dump() for s in body.existing_solutions or []]
    if "companies" in given:
        given["companies"] = [c.strip() for c in given["companies"] or [] if c and c.strip()]
    merged = {**doc, **given}
    if "market" in given and given["market"]:
        merged["region"] = given["market"]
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
