import hmac
import os
from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import TypeAdapter, ValidationError
from pymongo.errors import DuplicateKeyError

from lib.approval import queue_and_email
from lib.db import db
from lib.dates import today_iso
from lib.digest import send_daily_emails, send_digest_to
from lib.members import IN_ENV, RANK, ROLES, effective_role, is_pro, require_role
from lib.metrics import Metrics, compute as compute_metrics
from lib import monitoring
from lib.costs import month_spend
from lib.sweep import execute_sweep, running_sweep, start_sweep
from routers.review import ClaudeEdit, ClaudeReview, apply_decisions, apply_edits, apply_reviews
from models.schemas import (Alert, AdminUser, AdminUsers, EmailProblem, EmailReport, EmailRun, RoleIn, Spend, SweepRun,
                            utcnow)

router = APIRouter()
MAX_DECISIONS = 50


def app_base(request: Request) -> str:
    """The site's address for links in emails: APP_URL when set, so a scheduled call that reaches the
    backend on another host still links to the site; otherwise the address the request came in on."""
    configured = os.environ.get("APP_URL", "").strip().rstrip("/")
    if configured:
        return configured
    host = (request.headers.get("x-forwarded-host") or request.headers.get("host") or "").split(",")[0].strip()
    if host and not host.startswith(("localhost", "127.", "0.0.0.0")):
        return f"https://{host}"
    return os.environ.get("APP_URL", "").rstrip("/")


# ---------- admin: sweeps ----------

@router.post("/admin/sweeps", response_model=SweepRun)
async def run_sweep(background: BackgroundTasks, admin: dict = Depends(require_role("admin"))):
    if await running_sweep():
        raise HTTPException(409, "A sweep is already running")
    spend = await month_spend()
    if spend.reached:  # F11.2b
        await monitoring.limit_alert(spend)
        raise HTTPException(409, f"This month's AI limit is reached: ${spend.spent_usd:.2f} of "
                                 f"${spend.limit_usd:.2f}. Raise MONTHLY_AI_LIMIT_USD to sweep again this month.")
    run = await start_sweep("manual")
    background.add_task(execute_sweep, run.id)
    return run


@router.get("/admin/sweeps", response_model=list[SweepRun])
async def sweep_history(admin: dict = Depends(require_role("admin"))):
    docs = await db.sweeps.find({}, {"_id": 0}).sort("started_at", -1).limit(30).to_list(30)
    return [SweepRun(**d) for d in docs]


@router.get("/admin/spend", response_model=Spend)
async def monthly_spend(admin: dict = Depends(require_role("admin"))):
    """This month's sweep cost against the monthly limit (F11.2)."""
    return await month_spend()


@router.post("/cron/findings")
async def cron_findings(request: Request, background: BackgroundTasks):
    """A batch researched outside the app (research.py), sent by import-findings.yml. It fills the review queue
    and emails the admins what waits there (lib/approval.py)."""
    run_key = await _cron_run_key(request, "findings")
    if run_key is None:
        return {"accepted": True, "duplicate": True}
    body = await request.json()
    items = body.get("items")
    if not isinstance(items, list) or not items:
        raise HTTPException(400, "items must be a list of findings")
    background.add_task(queue_and_email, items, f"research-{today_iso()}", app_base(request), run_key)
    return {"accepted": True, "items": len(items)}


@router.post("/cron/decisions")
async def cron_decisions(request: Request):
    """The editor's choices from the Claude app, sent by apply-decisions.yml: wording fixes, Claude's source
    comparisons, then approvals and rejections. Answers what happened to each one.
    Not deduplicated by run id: only a pending finding can be decided, so a repeat changes nothing."""
    _check_cron_secret(request)
    try:
        body = await request.json()
    except ValueError:
        body = None
    lists = [body.get(k, []) for k in ("approve", "reject")] if isinstance(body, dict) else []
    if (not lists or not all(isinstance(x, list) and all(isinstance(u, str) for u in x) for x in lists)
            or sum(map(len, lists)) > MAX_DECISIONS):
        raise HTTPException(400, f"Send approve and reject lists of source addresses, up to {MAX_DECISIONS} in all")
    try:
        edits = TypeAdapter(list[ClaudeEdit]).validate_python(body.get("edits") or [])
        reviews = TypeAdapter(list[ClaudeReview]).validate_python(body.get("reviews") or [])
    except ValidationError as exc:
        raise HTTPException(400, "edits or reviews are not in the right form") from exc
    if not (any(lists) or edits or reviews) or max(len(edits), len(reviews)) > MAX_DECISIONS:
        raise HTTPException(400, f"Send 1 to {MAX_DECISIONS} choices, edits or reviews")
    done = await apply_edits(edits) + await apply_reviews(reviews)
    return {"results": done + await apply_decisions(*lists)}


@router.get("/admin/alerts", response_model=list[Alert])
async def alert_list(admin: dict = Depends(require_role("admin"))):
    """The latest failure alerts (F11.1a), whether or not they could be emailed."""
    return await monitoring.recent_alerts(30)


@router.post("/admin/digest-test")
async def digest_test(request: Request, admin: dict = Depends(require_role("admin"))):
    """Send the admin the email they would get now, to preview it. It doesn't count as sent: their real
    email still holds the same findings."""
    last = admin.get("last_test_digest_at")
    if last and utcnow() - last.replace(tzinfo=utcnow().tzinfo) < timedelta(minutes=1):
        raise HTTPException(429, "Wait a minute before sending another test")
    await db.users.update_one({"user_id": admin["user_id"]}, {"$set": {"last_test_digest_at": utcnow()}})
    sent = await send_digest_to(admin, app_base(request), today_iso(), record=False)
    return {"sent": sent, "to": admin.get("email", "")}


@router.get("/admin/metrics", response_model=Metrics)
async def metrics(admin: dict = Depends(require_role("admin"))):
    """The last 8 weeks of each measure, with its definition (F10.3)."""
    return await compute_metrics(8)


@router.get("/admin/email-runs", response_model=EmailReport)
async def email_runs(admin: dict = Depends(require_role("admin"))):
    """The last two weeks of daily email runs, and anyone not sent to in the last week (F8.3a)."""
    runs = await db.digest_runs.find({}, {"_id": 0}).sort("at", -1).limit(14).to_list(14)
    week_ago = (utcnow() - timedelta(days=7)).strftime("%Y-%m-%d")
    rows = await db.digest_sends.find({"status": {"$in": ["failed", "skipped"]}, "day": {"$gte": week_ago}}, {"_id": 0}) \
        .sort("updated_at", -1).limit(50).to_list(50)
    emails = {u["user_id"]: u.get("email", "") async for u in
              db.users.find({"user_id": {"$in": [r["user_id"] for r in rows]}}, {"_id": 0, "user_id": 1, "email": 1})}
    return EmailReport(
        runs=[EmailRun(**r) for r in runs],
        problems=[EmailProblem(email=emails.get(r["user_id"], r["user_id"]), day=r["day"], status=r["status"],
                               reason=r.get("reason", ""), attempts=r.get("attempts", 1)) for r in rows],
        blocked=await db.users.count_documents({**IN_ENV, "email_blocked": {"$exists": True}}))


# ---------- admin: users ----------

@router.get("/users", response_model=AdminUsers)
async def list_users(admin: dict = Depends(require_role("admin"))):
    people = await db.users.find(IN_ENV, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return AdminUsers(
        roles=[r for r in ROLES if RANK[r] <= RANK[admin["role"]]],
        users=[AdminUser(user_id=p["user_id"], email=p.get("email", ""), role=effective_role(p.get("role")),
                         is_pro=is_pro(p), created_at=p.get("created_at")) for p in people])


@router.patch("/users/{user_id}/role")
async def set_role(user_id: str, body: RoleIn, admin: dict = Depends(require_role("admin"))):
    if body.role not in ROLES or RANK[body.role] > RANK[admin["role"]]:
        raise HTTPException(status_code=403, detail="Not allowed")
    target = await db.users.find_one({"user_id": user_id, **IN_ENV}, {"_id": 0})
    if target is None:
        raise HTTPException(status_code=404, detail="Not found")
    if (effective_role(target.get("role")) == "admin" and body.role != "admin"
            and await db.users.count_documents({"role": "admin", **IN_ENV}) <= 1):
        raise HTTPException(status_code=409, detail="Keep at least one admin")
    await db.users.update_one({"user_id": user_id}, {"$set": {"role": body.role}})
    return {"user_id": user_id, "role": body.role}


# ---------- schedules (GitHub Actions: .github/workflows/scheduled-sweep.yml and daily-email.yml) ----------

def _check_cron_secret(request: Request) -> None:
    secret = os.environ.get("WEBHOOK_CRON_SECRET", "")
    auth = request.headers.get("authorization", "")
    token = auth[7:] if auth.lower().startswith("bearer ") else ""
    if not secret or not token or not hmac.compare_digest(token, secret):
        raise HTTPException(401, "Unauthorized")


async def _cron_run_key(request: Request, kind: str) -> str | None:
    """Checks the shared secret and records the run; None when this run was already received."""
    _check_cron_secret(request)
    try:
        envelope = await request.json()
    except ValueError:
        envelope = None
    if envelope is not None and not isinstance(envelope, dict):
        raise HTTPException(400, "Invalid body")
    run_key = request.headers.get("x-webhook-id") or (envelope or {}).get("run_id") or utcnow().strftime("%Y%m%d%H")
    try:
        await db.cron_runs.insert_one({"run_id": f"{kind}:{run_key}", "received_at": utcnow()})
    except DuplicateKeyError:
        return None
    return run_key


@router.post("/cron/sweep")
async def cron_sweep(request: Request, background: BackgroundTasks):
    """Once a day (F8.2a). It sends no email: the email has its own schedule, hours later (F8.2c)."""
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    if await _cron_run_key(request, "sweep") is None:
        return {"accepted": True, "duplicate": True}
    if await running_sweep():
        return {"accepted": True, "skipped": "sweep already running"}
    spend = await month_spend()
    if spend.reached:  # F11.2b: no new sweeps this month; the editors are told once
        await monitoring.limit_alert(spend)
        return {"accepted": True, "skipped": "monthly AI limit reached"}
    run = await start_sweep("schedule")
    background.add_task(execute_sweep, run.id)
    return {"accepted": True, "sweep_id": run.id}


@router.post("/cron/digest")
async def cron_digest(request: Request, background: BackgroundTasks):
    """The daily email run. Running it twice in a day sends nobody a second email (F8.2)."""
    if await _cron_run_key(request, "digest") is None:
        return {"accepted": True, "duplicate": True}
    background.add_task(send_daily_emails, app_base(request), today_iso())
    return {"accepted": True, "day": today_iso()}
