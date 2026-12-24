import asyncio
from contextlib import asynccontextmanager, suppress
from fastapi import FastAPI, APIRouter, HTTPException, Response
from fastapi.responses import FileResponse, HTMLResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
import logging
from pathlib import Path


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
from lib import share
from lib.db import client, db, ensure_indexes
from lib.members import pro_gate_on
from lib.monitoring import health_report
from lib.sweep import fail_stale_sweeps
from routers import account, admin, auth, billing, feedback, findings, prd, problems, review
from routers.findings import public_query
from seed import seed_if_empty
from starter import add_if_empty
from models.schemas import Health


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.index_task = asyncio.create_task(ensure_indexes())  # background: a big index build must not block boot
    tasks = [app.state.index_task]
    if os.environ.get("APP_URL", "").startswith("https://"):  # only online: local and test databases seed by hand
        tasks += [asyncio.create_task(seed_if_empty()), asyncio.create_task(add_if_empty())]
    await fail_stale_sweeps()
    yield
    for task in tasks:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
    client.close()


app = FastAPI(lifespan=lifespan)
api_router = APIRouter(prefix="/api")


@api_router.get("/")
async def root():
    return {"message": "Fintech Problem Radar API"}


@api_router.get("/health", response_model=Health)
async def health(response: Response):
    """For an uptime monitor or the host's health check (F11.1b): 503 only when the database does not answer.
    A late or failed sweep makes the status "degraded" but still answers 200, so the server isn't restarted for it."""
    report = await health_report()
    response.headers["Cache-Control"] = "no-store"
    if report.database == "down":
        response.status_code = 503
    return report


for module in (auth, findings, problems, prd, account, admin, review, billing, feedback):
    api_router.include_router(module.router)

# The deployed site and the API share one address, so browsers need no CORS. CORS_ORIGINS lists any other
# site allowed to call the API with cookies; empty means none (never "*", which would let any site try).
cors_origins = [o.strip().rstrip("/") for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()]
if cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_credentials=True,
        allow_origins=cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Include the router in the main app
app.include_router(api_router)

# The built React site (frontend/dist), served from the same address as /api when it exists. In local
# development Vite serves the site on :3000 instead and this does nothing until `yarn build` has run.
SITE_DIR = (ROOT_DIR.parent / "frontend" / "dist").resolve()

if (SITE_DIR / "index.html").is_file():
    @app.get("/{path:path}", include_in_schema=False)
    async def site(path: str):
        if path == "api" or path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        if path:
            file = (SITE_DIR / path).resolve()
            if file.is_relative_to(SITE_DIR) and file.is_file():
                # Files under assets/ have a content hash in their name, so they can be cached for good.
                cache = "public, max-age=31536000, immutable" if path.startswith("assets/") else "public, max-age=3600"
                return FileResponse(file, headers={"Cache-Control": cache})
        # A finding page gets its own title and share preview (F6.3d); the app takes over in the browser.
        found = share.finding_path(path)
        if found:
            is_demo, finding_id = found
            doc = await db.findings.find_one({"id": finding_id, **public_query(is_demo)},
                                             {"_id": 0, "title": 1, "summary": 1, "is_demo": 1})
            if doc:
                base = (SITE_DIR / "index.html").read_text(encoding="utf-8")
                url = f"{os.environ.get('APP_URL', '').rstrip('/')}/{path}" if os.environ.get("APP_URL") else ""
                return HTMLResponse(share.finding_page(base, doc, url, show_summary=is_demo or not pro_gate_on()),
                                    headers={"Cache-Control": "no-cache"})
        # Any other path is a page of the app (/live, /auth/verify, ...): the app's router picks it up.
        return FileResponse(SITE_DIR / "index.html", headers={"Cache-Control": "no-cache"})
