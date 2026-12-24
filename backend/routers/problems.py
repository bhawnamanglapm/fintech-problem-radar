"""Problem history routes (F13).

Editors (admins only, F13.1b) see a finding's group and similar findings, and can:
    link    put two findings in one group: a new group when neither has one (it needs a name), the other finding
            joins this one's group, or the other finding's whole group joins this one's (merge)
    unlink  take a finding out of its group (split); a group left with one finding is removed
    rename  change the group's name
Each change is recorded in the history of every finding it moved, with the reason.

Readers get "Seen before" (F13.1c): the other published findings about the same problem."""
from fastapi import APIRouter, Depends, HTTPException

from lib import problems
from lib.db import db
from lib.members import board_access, require_role
from models.schemas import (FindingGroup, GroupMember, GroupLinkIn, GroupReasonIn, ProblemGroup, RenameGroupIn, ReviewEntry,
                            SeenBefore, utcnow)
from routers.findings import public_query

router = APIRouter()
SUGGESTIONS = 8
MEMBER_FIELDS = {"_id": 0, "id": 1, "title": 1, "category": 1, "market": 1, "found_at": 1, "published_date": 1,
                 "status": 1}


def _who(admin: dict) -> str:
    return admin.get("email") or admin["user_id"]


async def _finding(finding_id: str, missing: str = "Finding not found") -> dict:
    doc = await db.findings.find_one({"id": finding_id}, {"_id": 0})
    if doc is None:
        raise HTTPException(404, missing)
    return doc


async def _record(doc: dict, action: str, by: str, reason: str, changes: dict) -> None:
    status = doc.get("status", "pending")
    await db.finding_reviews.insert_one(ReviewEntry(finding_id=doc["id"], action=action, by=by, reason=reason,
                                                    from_status=status, to_status=status, changes=changes).model_dump())


async def _group_view(doc: dict) -> FindingGroup:
    is_demo = doc.get("is_demo", False)
    gid = doc.get("group_id")
    group = await db.problem_groups.find_one({"id": gid}, {"_id": 0}) if gid else None
    members = await db.findings.find({"group_id": gid, "is_demo": is_demo}, MEMBER_FIELDS) \
        .sort("found_at", 1).to_list(1000) if group else []
    pool = await db.findings.find(
        {"is_demo": is_demo, "id": {"$ne": doc["id"]}, "status": {"$in": list(problems.LINKABLE)},
         "found_at": {"$gte": utcnow() - problems.LOOKBACK}, **({"group_id": {"$ne": gid}} if group else {})},
        {**MEMBER_FIELDS, "summary": 1}).sort("found_at", -1).limit(problems.POOL_MAX).to_list(problems.POOL_MAX)
    mine = problems.words(f"{doc.get('title') or ''} {doc.get('summary') or ''}")
    scored = [(problems.similarity(mine, problems.words(f"{p.get('title') or ''} {p.get('summary') or ''}")), p)
              for p in pool]
    best = sorted((s for s in scored if s[0] >= problems.MIN_SIMILARITY), key=lambda s: -s[0])[:SUGGESTIONS]
    return FindingGroup(group=ProblemGroup(**group) if group else None,
                        members=[GroupMember(**m) for m in members],
                        suggestions=[GroupMember(**p) for _, p in best])


@router.get("/admin/findings/{finding_id}/group", response_model=FindingGroup)
async def finding_group(finding_id: str, admin: dict = Depends(require_role("admin"))):
    return await _group_view(await _finding(finding_id))


@router.post("/admin/findings/{finding_id}/link", response_model=FindingGroup)
async def link_findings(finding_id: str, body: GroupLinkIn, admin: dict = Depends(require_role("admin"))):
    a = await _finding(finding_id)
    b = await _finding(body.other_id, "The other finding was not found")
    if a["id"] == b["id"]:
        raise HTTPException(422, "Pick another finding to link with")
    if a.get("is_demo", False) != b.get("is_demo", False):
        raise HTTPException(422, "A sample finding and a live finding can't be linked")
    ga, gb = a.get("group_id"), b.get("group_id")
    if ga and ga == gb:
        raise HTTPException(409, "These findings are already in the same group")
    who, reason = _who(admin), body.reason.strip()
    if not ga and not gb:
        name = problems.problem_name(body.problem)
        if len(name) < 3:
            raise HTTPException(422, "Name the problem the two findings share")
        gid, moved_ids = await problems.new_group(name, a.get("is_demo", False), who), [a["id"], b["id"]]
    elif ga and not gb:
        gid, moved_ids = ga, [b["id"]]
    elif gb and not ga:
        gid, moved_ids = gb, [a["id"]]
    else:  # merge the other finding's group into this one's
        gid = ga
        moved_ids = [d["id"] async for d in db.findings.find({"group_id": gb}, {"_id": 0, "id": 1})]
    moved = await db.findings.find({"id": {"$in": moved_ids}}, {"_id": 0}).to_list(len(moved_ids) or 1)
    await db.findings.update_many({"id": {"$in": moved_ids}}, {"$set": {"group_id": gid}})
    if ga and gb:
        await db.problem_groups.delete_one({"id": gb})
    await db.problem_groups.update_one({"id": gid}, {"$set": {"updated_at": utcnow()}})
    for doc in moved:
        await _record(doc, "link", who, reason, {"group_id": [doc.get("group_id"), gid]})
    if a["id"] not in moved_ids:
        await _record(a, "link", who, reason, {"linked_with": [None, b["id"]]})
    return await _group_view(await _finding(finding_id))


@router.post("/admin/findings/{finding_id}/unlink", response_model=FindingGroup)
async def unlink_finding(finding_id: str, body: GroupReasonIn, admin: dict = Depends(require_role("admin"))):
    a = await _finding(finding_id)
    gid = a.get("group_id")
    if not gid:
        raise HTTPException(409, "This finding is not in a group")
    who, reason = _who(admin), body.reason.strip()
    await db.findings.update_one({"id": a["id"]}, {"$set": {"group_id": None}})
    await _record(a, "unlink", who, reason, {"group_id": [gid, None]})
    left = await db.findings.find({"group_id": gid}, {"_id": 0}).to_list(1000)
    if len(left) < 2:  # one finding is not a group
        await db.findings.update_many({"group_id": gid}, {"$set": {"group_id": None}})
        for doc in left:
            await _record(doc, "unlink", who, f"its group was left with one finding: {reason}", {"group_id": [gid, None]})
        await db.problem_groups.delete_one({"id": gid})
    else:
        await db.problem_groups.update_one({"id": gid}, {"$set": {"updated_at": utcnow()}})
    return await _group_view(await _finding(finding_id))


@router.patch("/admin/findings/{finding_id}/group", response_model=FindingGroup)
async def rename_group(finding_id: str, body: RenameGroupIn, admin: dict = Depends(require_role("admin"))):
    a = await _finding(finding_id)
    group = await db.problem_groups.find_one({"id": a.get("group_id")}, {"_id": 0}) if a.get("group_id") else None
    if group is None:
        raise HTTPException(409, "This finding is not in a group")
    name = problems.problem_name(body.problem)
    if len(name) < 3:
        raise HTTPException(422, "Give the problem a name of at least 3 characters")
    if name == group["problem"]:
        raise HTTPException(400, "Nothing changed")
    await db.problem_groups.update_one({"id": group["id"]}, {"$set": {"problem": name, "updated_at": utcnow()}})
    await _record(a, "rename", _who(admin), body.reason.strip(), {"problem": [group["problem"], name]})
    return await _group_view(a)


# ---------- what readers see (F13.1c) ----------

@router.get("/demo/findings/{finding_id}/seen-before", response_model=SeenBefore)
async def demo_seen_before(finding_id: str):
    doc = await db.findings.find_one({"id": finding_id, **public_query(True)}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Finding not found")
    return await problems.seen_before(doc)


@router.get("/findings/{finding_id}/seen-before", response_model=SeenBefore)
async def live_seen_before(finding_id: str, _: None = Depends(board_access)):
    doc = await db.findings.find_one({"id": finding_id, **public_query(False)}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Finding not found")
    return await problems.seen_before(doc)
