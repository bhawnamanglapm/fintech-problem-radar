import hmac
import os
from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pymongo.errors import DuplicateKeyError

from lib.db import db
from lib.digest import send_digest_to, send_scheduled_digests, slot_for_now
from lib.members import IN_ENV, RANK, ROLES, effective_role, is_pro, require_role
from lib.sweep import execute_sweep, running_sweep, start_sweep
from models.schemas import AdminUser, AdminUsers, RoleIn, SweepRun, utcnow

router = APIRouter()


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
    run = await start_sweep("manual")
    background.add_task(execute_sweep, run.id)
    return run


@router.get("/admin/sweeps", response_model=list[SweepRun])
async def sweep_history(admin: dict = Depends(require_role("admin"))):
    docs = await db.sweeps.find({}, {"_id": 0}).sort("started_at", -1).limit(30).to_list(30)
    return [SweepRun(**d) for d in docs]


@router.post("/admin/digest-test")
async def digest_test(request: Request, admin: dict = Depends(require_role("admin"))):
    """Send the admin their own digest of the last 24h, to preview the email."""
    last = admin.get("last_test_digest_at")
    if last and utcnow() - last.replace(tzinfo=utcnow().tzinfo) < timedelta(minutes=1):
        raise HTTPException(429, "Wait a minute before sending another test")
    await db.users.update_one({"user_id": admin["user_id"]}, {"$set": {"last_test_digest_at": utcnow()}})
    member = {**admin, "last_digest_at": utcnow() - timedelta(days=1)}
    sent = await send_digest_to(member, app_base(request), f"test-{utcnow().strftime('%Y%m%d%H%M')}")
    return {"sent": sent, "to": admin.get("email", "")}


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


# ---------- scheduled sweep (GitHub Actions: .github/workflows/scheduled-sweep.yml) ----------

async def _sweep_then_digest(run_id: str, base: str, slot: int, run_key: str) -> None:
    await execute_sweep(run_id)
    await send_scheduled_digests(base, slot, run_key)


@router.post("/cron/sweep")
async def cron_sweep(request: Request, background: BackgroundTasks):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    secret = os.environ.get("WEBHOOK_CRON_SECRET", "")
    auth = request.headers.get("authorization", "")
    token = auth[7:] if auth.lower().startswith("bearer ") else ""
    if not secret or not token or not hmac.compare_digest(token, secret):
        raise HTTPException(401, "Unauthorized")
    try:
        envelope = await request.json()
    except ValueError:
        envelope = None
    if envelope is not None and not isinstance(envelope, dict):
        raise HTTPException(400, "Invalid body")
    run_key = request.headers.get("x-webhook-id") or (envelope or {}).get("run_id") or utcnow().strftime("%Y%m%d%H")
    try:
        await db.cron_runs.insert_one({"run_id": run_key, "received_at": utcnow()})
    except DuplicateKeyError:
        return {"accepted": True, "duplicate": True}
    if await running_sweep():
        return {"accepted": True, "skipped": "sweep already running"}
    run = await start_sweep("schedule")
    background.add_task(_sweep_then_digest, run.id, app_base(request), slot_for_now(), run_key)
    return {"accepted": True, "sweep_id": run.id}
