import os
import re
from collections import Counter
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from lib import auth, problems
from lib.db import db
from lib.dates import today_iso
from lib.members import board_access, current_member, has_pro_access, pro_gate_on
from models.schemas import (CATEGORIES, MARKETS, CorrectionItem, PublicConfig, CountItem, DailyPoint, ErrorReport, ErrorReportIn, Facets,
                            FindingList, FindingPublic, FindingTeaser, PublicStats, SweepPoint, Trends, split_choices,
                            utcnow)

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


def choices(value: str, allowed: list[str], name: str) -> list[str]:
    """A comma-separated filter from the page address; an unknown value is a 422 naming it."""
    try:
        return split_choices(value, allowed, name)
    except ValueError as e:
        raise HTTPException(422, str(e).capitalize()) from None


def build_query(is_demo: bool, q: str, categories: list[str], severity_min: int, markets: list[str],
                brand: str) -> dict:
    """Every filter must match (F7.1a): any of the categories and any of the markets. A Global finding spans
    several markets, so choosing any market includes it."""
    query: dict = public_query(is_demo)
    if q.strip():
        rx = {"$regex": re.escape(q.strip()), "$options": "i"}
        query["$or"] = [{"title": rx}, {"summary": rx}, {"companies": rx}, {"product_idea": rx}, {"impact": rx}]
    if categories:
        query["category"] = {"$in": categories}
    if severity_min:
        query["severity"] = {"$gte": severity_min}
    if markets:
        query["market"] = {"$in": sorted({*markets, "Global"})}
    if brand:
        query["companies"] = {"$regex": f"^{re.escape(brand)}$", "$options": "i"}
    return query


async def list_findings(is_demo: bool, q: str, category: str, severity_min: int, market: str, brand: str,
                        sort: str, page: int = 1, page_size: int = 50) -> FindingList:
    """One page of results (F6.2b), newest or most severe first; the id breaks ties so pages never overlap."""
    query = build_query(is_demo, q, choices(category, CATEGORIES, "category"), severity_min,
                        choices(market, MARKETS, "market"), brand)
    order = [("severity", -1), ("found_at", -1)] if sort == "severity" else [("found_at", -1), ("severity", -1)]
    docs = await db.findings.find(query, {"_id": 0}).sort([*order, ("id", 1)]) \
        .skip((page - 1) * page_size).limit(page_size).to_list(page_size)
    total = await db.findings.count_documents(query)
    # FindingPublic drops the editor's fields (status, reviewed_by, ...): public routes never return them.
    return FindingList(items=[FindingPublic(**d) for d in docs], total=total, page=page, page_size=page_size,
                       has_more=page * page_size < total)


PAGE_SIZE = 50
FilterQ = dict(q=Query(""), category=Query(""), severity_min=Query(0, ge=0, le=5), market=Query(""),
               brand=Query(""), sort=Query("newest", pattern="^(newest|severity)$"),
               page=Query(1, ge=1, le=1000), page_size=Query(PAGE_SIZE, ge=1, le=100))


@router.get("/public/config", response_model=PublicConfig)
async def public_config():
    return PublicConfig(pro_gate=pro_gate_on(), contact_email=os.environ.get("CONTACT_EMAIL", "").strip() or None)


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
    brands = Counter()
    async for d in db.findings.find(match, {"_id": 0, "companies": 1}):
        brands.update(c.strip() for c in d.get("companies", []) if c and c.strip())
    return Facets(brands=[b for b, _ in brands.most_common(40)])


SEARCHES_PER_MINUTE = 120  # board pages and searches from one address (F11.3a); a person filtering makes a few


async def search_limit(request: Request) -> None:
    await auth.rate_limit(f"search-ip:{auth.client_ip(request)}", SEARCHES_PER_MINUTE, 60)


@router.get("/demo/findings", response_model=FindingList)
async def demo_findings(q: str = FilterQ["q"], category: str = FilterQ["category"], severity_min: int = FilterQ["severity_min"],
                        market: str = FilterQ["market"], brand: str = FilterQ["brand"], sort: str = FilterQ["sort"],
                        page: int = FilterQ["page"], page_size: int = FilterQ["page_size"],
                        _: None = Depends(search_limit)):
    return await list_findings(True, q, category, severity_min, market, brand, sort, page, page_size)


@router.get("/demo/findings/{finding_id}", response_model=FindingPublic)
async def demo_finding(finding_id: str):
    doc = await db.findings.find_one({"id": finding_id, **public_query(True)}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Finding not found")
    return FindingPublic(**doc)


@router.get("/findings", response_model=FindingList)
async def live_findings(q: str = FilterQ["q"], category: str = FilterQ["category"], severity_min: int = FilterQ["severity_min"],
                        market: str = FilterQ["market"], brand: str = FilterQ["brand"], sort: str = FilterQ["sort"],
                        page: int = FilterQ["page"], page_size: int = FilterQ["page_size"],
                        _: None = Depends(board_access), _limit: None = Depends(search_limit)):
    return await list_findings(False, q, category, severity_min, market, brand, sort, page, page_size)


@router.get("/findings/{finding_id}", response_model=FindingPublic)
async def live_finding(finding_id: str, _: None = Depends(board_access)):
    doc = await db.findings.find_one({"id": finding_id, **public_query(False)}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Finding not found")
    return FindingPublic(**doc)


@router.get("/trends", response_model=Trends)
async def trends(request: Request):
    """Open to everyone while the Pro gate is off (F6.2). With it on: signed-in members get the summary, Pro the rest."""
    full = not pro_gate_on() or has_pro_access(await current_member(await auth.require_user(request)))
    live = public_query(False)
    docs = await db.findings.find(live, {"_id": 0, "id": 1, "title": 1, "category": 1, "severity": 1, "market": 1,
                                         "companies": 1, "found_at": 1, "group_id": 1}).to_list(20000)
    by_cat = Counter(d["category"] for d in docs)
    sev = Counter(d["severity"] for d in docs)
    out = Trends(
        is_full=full, total=len(docs),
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
    markets = Counter(d.get("market") or "Unknown" for d in docs)
    out.daily = daily_counts(docs, days)
    out.sweeps_daily = [SweepPoint(date=d, count=sweeps.get(d, 0)) for d in days]
    out.top_brands = [CountItem(name=b, count=n) for b, n in brands.most_common(10)]
    out.markets = [CountItem(name=m, count=n) for m, n in markets.most_common()]
    out.repeated, out.repeated_by_market, out.repeated_by_category = await problems.repeated_problems(docs)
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
