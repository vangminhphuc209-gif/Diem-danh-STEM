"""
backend/app/main.py — FastAPI REST API Entry Point
Frontend web chạy RIÊNG BIỆT trên port khác hoặc serve bởi Nginx.
Backend CHỈ xử lý: /api/v1/*, /ws/*, /uploads/*, /health, /docs
"""
import logging, time
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse

from app.config import (
    APP_TITLE, APP_VERSION, APP_DESCRIPTION, APP_DEBUG,
    CORS_ORIGINS, UPLOAD_DIR
)
from app.database import init_db, cleanup_expired_tokens
from app.routers import auth, schools, students, attendance, disputes, leaves, classes, cameras, websocket, platform, health, compliance, biometric, notifications

# ── Logging ──────────────────────────────────────
logging.basicConfig(
    level=logging.DEBUG if APP_DEBUG else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%H:%M:%S"
)
log = logging.getLogger("stem")


# ── Lifespan (FastAPI modern startup / shutdown) ───
@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("=" * 60)
    log.info(f"  {APP_TITLE} v{APP_VERSION}  [BACKEND ONLY]")
    log.info("  Frontend: http://localhost:5173  (run separately)")
    log.info("=" * 60)
    init_db()
    cleanup_expired_tokens()
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    log.info("[App] Backend API ready.")
    yield
    log.info("[App] Backend shutdown complete.")


# ── FastAPI App ───────────────────────────────────
app = FastAPI(
    title=APP_TITLE,
    version=APP_VERSION,
    description=APP_DESCRIPTION,
    docs_url="/docs" if APP_DEBUG else None,
    redoc_url="/redoc" if APP_DEBUG else None,
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────
has_wildcard = "*" in CORS_ORIGINS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o for o in CORS_ORIGINS if o != "*"] if has_wildcard else CORS_ORIGINS,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?$" if (has_wildcard or APP_DEBUG) else None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Process-Time-ms"],
)

# ── Timing Middleware ─────────────────────────────
@app.middleware("http")
async def timing_middleware(request: Request, call_next):
    start    = time.time()
    response = await call_next(request)
    response.headers["X-Process-Time-ms"] = f"{(time.time()-start)*1000:.1f}"
    return response

# ── API Routers ───────────────────────────────────
app.include_router(platform.router)
app.include_router(auth.router)
app.include_router(schools.router)
app.include_router(students.router)
app.include_router(attendance.router)
app.include_router(disputes.router)
app.include_router(leaves.router)
app.include_router(classes.router)
app.include_router(cameras.router)
app.include_router(websocket.router)
app.include_router(health.router)
app.include_router(compliance.router)
app.include_router(biometric.router)
app.include_router(notifications.router)

# ── Uploads (user-generated files only) ──────────
if UPLOAD_DIR.exists():
    app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

from starlette.responses import FileResponse

# ── Frontend Web Static Files (All-in-One Serving) ──
FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend-web"

@app.get("/")
async def root(request: Request):
    accept = request.headers.get("accept", "")
    if "text/html" in accept and FRONTEND_DIR.exists() and (FRONTEND_DIR / "index.html").exists():
        return FileResponse(FRONTEND_DIR / "index.html")
    return {
        "service": APP_TITLE,
        "version": APP_VERSION,
        "status": "running",
        "docs": "/docs",
    }

if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

