"""
backend/app/main.py — FastAPI REST API Entry Point
Frontend web chạy RIÊNG BIỆT trên port khác hoặc serve bởi Nginx.
Backend CHỈ xử lý: /api/v1/*, /ws/*, /uploads/*, /health, /docs
"""
import logging, time
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from starlette.responses import FileResponse

from app.config import (
    APP_TITLE, APP_VERSION, APP_DESCRIPTION, APP_DEBUG,
    CORS_ORIGINS, UPLOAD_DIR
)
from app.core.security import decode_access_token
from app.core.deps import is_token_blacklisted
from app.core.upload_access import authorize_upload
from app.config import JWT_EXPIRE_HOURS
from app.database import init_db, cleanup_expired_tokens
from app.services.cleanup_service import start_cleanup_scheduler, stop_cleanup_scheduler
from app.routers import auth, schools, students, attendance, disputes, leaves, classes, cameras, websocket, platform, health, compliance, biometric, notifications, posts, honor, parents, users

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
    start_cleanup_scheduler()
    log.info("[App] Backend API ready.")
    yield
    stop_cleanup_scheduler()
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
    allow_origin_regex=(
        r"https?://(localhost|127\.0\.0\.1)(:\d+)?" if (has_wildcard or APP_DEBUG) else None
    ),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With", "Accept", "Origin"],
    expose_headers=["X-Process-Time-ms"],
)

# ── Security & Timing Middleware ─────────────────
@app.middleware("http")
async def security_and_timing_middleware(request: Request, call_next):
    start    = time.time()
    response = await call_next(request)
    response.headers["X-Process-Time-ms"] = f"{(time.time()-start)*1000:.1f}"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["X-Permitted-Cross-Domain-Policies"] = "none"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), payment=()"
    if not APP_DEBUG:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    path = request.url.path
    if path.startswith("/api/v1/auth") or path.startswith("/api/v1/platform") or "/compliance/" in path:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    if path.startswith("/uploads/faces/") or path.startswith("/uploads/proofs/") or path.startswith("/uploads/test_proofs/"):
        # Ảnh sinh trắc học: không cho trình duyệt / proxy lưu cache dùng chung
        response.headers["Cache-Control"] = "private, no-store"

    # Đồng bộ cookie HttpOnly `access_token` với token Bearer hợp lệ của trang web,
    # để thẻ <img src="/uploads/..."> (không gửi được header) vẫn được xác thực.
    # Cookie HttpOnly nên JavaScript (kể cả mã độc XSS) không đọc được.
    if path == "/api/v1/auth/logout":
        response.delete_cookie("access_token", path="/uploads")
    elif path.startswith("/api/") and response.status_code < 400:
        auth_header = request.headers.get("authorization", "")
        if auth_header.startswith("Bearer "):
            bearer = auth_header.removeprefix("Bearer ").strip()
            if bearer and request.cookies.get("access_token") != bearer:
                claims = decode_access_token(bearer)
                if claims and not is_token_blacklisted(claims.get("jti")):
                    response.set_cookie(
                        "access_token", bearer,
                        max_age=JWT_EXPIRE_HOURS * 3600,
                        httponly=True,
                        secure=(request.url.scheme == "https"),
                        samesite="strict",
                        path="/uploads",
                    )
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
app.include_router(posts.router)
app.include_router(honor.router)
app.include_router(parents.router)
app.include_router(users.router)

# ── Uploads (protected sensitive docs + path traversal guard) ──────────
@app.get("/uploads/{file_path:path}")
async def serve_upload_file(file_path: str, request: Request):
    upload_root = UPLOAD_DIR.resolve()
    target = (upload_root / file_path).resolve()
    if not target.is_relative_to(upload_root) or not target.is_file():
        raise HTTPException(404, "Không tìm thấy tệp.")

    norm_rel = target.relative_to(upload_root).as_posix()
    # Ảnh khuôn mặt / bằng chứng / ảnh đại diện: chỉ người có quyền mới xem được
    authorize_upload(norm_rel, request)
    is_idcard = norm_rel.startswith("idcard_") or "/idcard_" in norm_rel
    is_report = norm_rel.startswith("reports/")

    if is_idcard or is_report:
        auth_header = request.headers.get("authorization", "")
        jwt_token = request.cookies.get("access_token")
        if not jwt_token and auth_header.startswith("Bearer "):
            jwt_token = auth_header.removeprefix("Bearer ").strip()
        claims = decode_access_token(jwt_token) if jwt_token else None
        if not claims or is_token_blacklisted(claims.get("jti")):
            raise HTTPException(401, "Yêu cầu đăng nhập để xem tài liệu bảo mật.")

        if is_idcard:
            role = claims.get("role", "")
            uid = str(claims.get("user_id") or claims.get("sub") or "")
            fname = target.name
            owner_prefix = f"idcard_{uid}_"
            if role not in ("ADMIN", "PLATFORM_ADMIN", "HEADMASTER", "INSPECTOR", "TEACHER") and not fname.startswith(owner_prefix):
                log.warning(f"[SECURITY_AUDIT] Unauthorized ID card access attempt by user {uid} on {fname}")
                raise HTTPException(403, "Không có quyền xem giấy tờ tùy thân này.")

    return FileResponse(target)

# ── Frontend Web Static Files (All-in-One Serving) ──
FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend-web"
DIST_DIR = FRONTEND_DIR / "dist"
APP_DIR = FRONTEND_DIR / "app"
ASSETS_DIR = FRONTEND_DIR / "assets"

# 1. Mount Dashboard Quản Trị Chuyên Sâu (/app/index.html)
if APP_DIR.exists():
    app.mount("/app", StaticFiles(directory=str(APP_DIR), html=True), name="dashboard_app")

# 2. Mount Assets Dùng Chung (CSS, JS, Biometric Face Scanner, Models & Bundles)
if ASSETS_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="shared_assets")

SERVE_DIR = DIST_DIR if (DIST_DIR.exists() and (DIST_DIR / "index.html").exists()) else FRONTEND_DIR

@app.get("/health")
async def health_check_alias():
    return {
        "status": "alive",
        "service": APP_TITLE,
        "version": APP_VERSION,
        "mode": "development" if APP_DEBUG else "production",
    }

@app.get("/config.js")
async def serve_config_js():
    cfg = FRONTEND_DIR / "config.js"
    if cfg.exists():
        return FileResponse(cfg, media_type="application/javascript")
    raise HTTPException(404, "config.js not found")

@app.get("/sw.js")
async def serve_sw_js():
    sw = FRONTEND_DIR / "sw.js"
    if sw.exists():
        return FileResponse(sw, media_type="application/javascript")
    raise HTTPException(404, "sw.js not found")

@app.get("/manifest.json")
@app.get("/manifest.webmanifest")
async def serve_manifest():
    m = FRONTEND_DIR / "manifest.json"
    if m.exists():
        return FileResponse(m, media_type="application/manifest+json")
    raise HTTPException(404, "manifest not found")

@app.get("/")
@app.get("/index.html")
async def root(request: Request):
    if request.url.path == "/index.html" and (SERVE_DIR / "index.html").exists():
        return FileResponse(SERVE_DIR / "index.html")
    accept = request.headers.get("accept", "")
    if "text/html" in accept and (SERVE_DIR / "index.html").exists():
        return FileResponse(SERVE_DIR / "index.html")
    return {
        "service": APP_TITLE,
        "version": APP_VERSION,
        "status": "running",
        "docs": "/docs",
    }

# 3. Mount Trang Chủ Web SPA
if SERVE_DIR.exists():
    app.mount("/", StaticFiles(directory=str(SERVE_DIR), html=True), name="frontend")

