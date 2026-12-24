import re
from collections import Counter
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from lib import auth
from lib.db import db
from lib.dates import today_iso
from lib.members import current_member, has_pro_access, require_pro
from models.schemas import (CATEGORIES, CorrectionItem, CountItem, DailyPoint, ErrorReport, ErrorReportIn, Facets,
                            FindingList, FindingPublic, FindingTeaser, PublicStats, SweepPoint, Trends, utcnow)

router = APIRouter()


def daily_counts(docs: list[dict], days: list[str]) -> list[DailyPoint]:
    """One point per day in `days`: the total and a count for every category (0 when none). Findings from
    other days are skipped; one with a category no longer in CATEGORIES counts only towards the total."""
    daily = {d: DailyPoint(date=d, by_category={c: 0 for c in CATEGORIES}) for d in days}
    for doc in docs:
        point = daily.get(doc["found_at"].strftime("%Y-%m-%d"))
        if point is None:
            continue
        point.total += 1
        if doc.get("category") in point.by_category:
            point.by_category[doc["category"]] += 1
    return list(daily.values())


def public_query(is_demo: bool) -> dict:
    """Every public read starts here (F5.1): only published findings, never pending, rejected or withdrawn ones."""
    return {"is_demo": is_demo, "status": "published"}


def build_query(is_demo: bool, q: str, category: str, severity_min: int, region: str, brand: str) -> dict:
    query: dict = public_query(is_demo)
    if q.strip():
        rx = {"$regex": re.escape(q.strip()), "$options": "i"}
        query["$or"] = [{"title": rx}, {"summary": rx}, {"companies": rx}, {"product_idea": rx}, {"impact": rx}]
    if category in CATEGORIES:
        query["category"] = category
    if severity_min:
        query["severity"] = {"$gte": severity_min}
    if region:
        query["region"] = region
    if brand:
        query["companies"] = {"$regex": f"^{re.escape(brand)}$", "$options": "i"}
    return query


async def list_findings(is_demo: bool, q: str, category: str, severity_min: int, region: str, brand: str,
                        sort: str) -> FindingList:
    query = build_query(is_demo, q, category, severity_min, region, brand)
    order = [("severity", -1), ("found_at", -1)] if sort == "severity" else [("found_at", -1), ("severity", -1)]
    docs = await db.findings.find(query, {"_id": 0}).sort(order).limit(300).to_list(300)
    # FindingPublic drops the editor's fields (status, reviewed_by, ...): public routes never return them.
    return FindingList(items=[FindingPublic(**d) for d in docs], total=await db.findings.count_documents(query))


FilterQ = dict(q=Query(""), category=Query(""), severity_min=Query(0, ge=0, le=5), region=Query(""),
               brand=Query(""), sort=Query("newest", pattern="^(newest|severity)$"))


@router.get("/public/stats", response_model=PublicStats)
async def public_stats():
    last = await db.sweeps.find_one({"status": "completed"}, {"_id": 0, "finished_at": 1}, sort=[("finished_at", -1)])
    start_of_day = utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    live = public_query(False)
    cats = {c["_id"]: c["n"] async for c in db.findings.aggregate(
        [{"$match": live}, {"$group": {"_id": "$category", "n": {"$sum": 1}}}])}
    sources = await db.findings.distinct("source_name", live)
    return PublicStats(
        last_sweep_at=last["finished_at"] if last else None,
        findings_today=await db.findings.count_documents({**live, "published_at": {"$gte": start_of_day}}),
        findings_total=await db.findings.count_documents(live),
        sweeps_total=await db.sweeps.count_documents({"status": "completed"}),
        subscribers=await db.users.count_documents({}),
        sources_scanned=len([s for s in sources if s]),
        category_counts={c: cats.get(c, 0) for c in CATEGORIES},
    )


RECENT_COUNT = 3


@router.get("/public/recent", response_model=list[FindingTeaser])
async def public_recent():
    """The newest published live findings for the homepage, with source and product idea (F6.1). Never the demo
    samples: with no live findings the list is empty and the page says so."""
    docs = await db.findings.find(public_query(False), {"_id": 0}) \
        .sort([("published_at", -1), ("severity", -1)]).limit(RECENT_COUNT).to_list(RECENT_COUNT)
    return [FindingTeaser(**d) for d in docs]


@router.get("/facets", response_model=Facets)
async def facets(demo: bool = False):
    match = public_query(demo)
    regions = sorted(r for r in await db.findings.distinct("region", match) if r)
    brands = Counter()
    async for d in db.findings.find(match, {"_id": 0, "companies": 1}):
        brands.update(c.strip() for c in d.get("companies", []) if c and c.strip())
    return Facets(regions=regions, brands=[b for b, _ in brands.most_common(40)])


@router.get("/demo/findings", response_model=FindingList)
async def demo_findings(q: str = FilterQ["q"], category: str = FilterQ["category"], severity_min: int = FilterQ["severity_min"],
                        region: str = FilterQ["region"], brand: str = FilterQ["brand"], sort: str = FilterQ["sort"]):
    return await list_findings(True, q, category, severity_min, region, brand, sort)


@router.get("/demo/findings/{finding_id}", response_model=FindingPublic)
async def demo_finding(finding_id: str):
    doc = await db.findings.find_one({"id": finding_id, **public_query(True)}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Finding not found")
    return FindingPublic(**doc)


@router.get("/findings", response_model=FindingList)
async def live_findings(q: str = FilterQ["q"], category: str = FilterQ["category"], severity_min: int = FilterQ["severity_min"],
                        region: str = FilterQ["region"], brand: str = FilterQ["brand"], sort: str = FilterQ["sort"],
                        member: dict = Depends(require_pro)):
    return await list_findings(False, q, category, severity_min, region, brand, sort)


@router.get("/findings/{finding_id}", response_model=FindingPublic)
async def live_finding(finding_id: str, member: dict = Depends(require_pro)):
    doc = await db.findings.find_one({"id": finding_id, **public_query(False)}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Finding not found")
    return FindingPublic(**doc)


@router.get("/trends", response_model=Trends)
async def trends(member: dict = Depends(current_member)):
    live = public_query(False)
    docs = await db.findings.find(live, {"_id": 0, "category": 1, "severity": 1, "region": 1, "companies": 1,
                                         "found_at": 1}).to_list(20000)
    by_cat = Counter(d["category"] for d in docs)
    sev = Counter(d["severity"] for d in docs)
    out = Trends(
        is_full=has_pro_access(member), total=len(docs),
        by_category=[CountItem(name=c, count=by_cat.get(c, 0)) for c in CATEGORIES],
        severity=[CountItem(name=str(s), count=sev.get(s, 0)) for s in range(1, 6)],
    )
    if not out.is_full:
        return out
    today = today_iso()
    days = [(utcnow() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(29, -1, -1)]
    if days[-1] != today:
        days.append(today)
    sweeps = Counter()
    async for s in db.sweeps.find({"status": "completed"}, {"_id": 0, "started_at": 1}):
        sweeps[s["started_at"].strftime("%Y-%m-%d")] += 1
    brands = Counter(c.strip() for d in docs for c in d.get("companies", []) if c and c.strip())
    regions = Counter(d.get("region") or "Unknown" for d in docs)
    out.daily = daily_counts(docs, days)
    out.sweeps_daily = [SweepPoint(date=d, count=sweeps.get(d, 0)) for d in days]
    out.top_brands = [CountItem(name=b, count=n) for b, n in brands.most_common(10)]
    out.regions = [CountItem(name=r, count=n) for r, n in regions.most_common(8)]
    return out


# ---------- corrections and error reports (F5.4) ----------

@router.get("/public/corrections", response_model=list[CorrectionItem])
async def corrections():
    """Published live findings an editor corrected after publishing, newest correction first."""
    docs = await db.findings.find({**public_query(False), "corrected_at": {"$ne": None}},
                                  {"_id": 0, "id": 1, "title": 1, "correction_note": 1, "corrected_at": 1}) \
        .sort("corrected_at", -1).limit(100).to_list(100)
    return [CorrectionItem(**d) for d in docs if d.get("correction_note")]


REPORTS_PER_HOUR = 5


@router.post("/findings/{finding_id}/report", status_code=201)
async def report_error(finding_id: str, body: ErrorReportIn, request: Request):
    """A reader reports an error in a published finding (F5.4c). Open to everyone, signed in or not."""
    auth.check_origin(request)
    await auth.rate_limit(f"report-ip:{auth.client_ip(request)}", REPORTS_PER_HOUR, 3600)
    doc = await db.findings.find_one({"id": finding_id, "status": "published"}, {"_id": 0, "is_demo": 1})
    if doc is None:
        raise HTTPException(404, "Finding not found")
    report = ErrorReport(finding_id=finding_id, is_demo=doc.get("is_demo", False), message=body.message.strip(),
                         email=body.email, user_id=await auth.session_user_id(request))
    await db.error_reports.insert_one(report.model_dump())
    return {"received": True}
