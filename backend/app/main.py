"""
backend/app/main.py — FastAPI REST API Entry Point
Frontend web chạy RIÊNG BIỆT trên port khác hoặc serve bởi Nginx.
Backend CHỈ xử lý: /api/v1/*, /ws/*, /uploads/*, /health, /docs
"""
import logging, re, time
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, RedirectResponse, Response
from starlette.responses import FileResponse
import mimetypes

from app.config import (
    APP_TITLE, APP_VERSION, APP_DESCRIPTION, APP_DEBUG,
    CORS_ORIGINS, UPLOAD_DIR, MAX_REQUEST_BODY_MB, MAX_RULES_FILE_MB
)
from app.core.security import decode_access_token
from app.core.deps import is_token_blacklisted
from app.core.rate_limit import is_https_request
from app.core.crypto import ensure_private_dir
from app.core.upload_access import authorize_upload
from app.config import JWT_EXPIRE_HOURS
from app.database import init_db, cleanup_expired_tokens
from app.services.cleanup_service import start_cleanup_scheduler, stop_cleanup_scheduler
from app.routers import auth, schools, students, attendance, disputes, leaves, classes, cameras, websocket, platform, health, compliance, biometric, notifications, posts, honor, parents, users, emulation, trends, assistant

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
    ensure_private_dir(UPLOAD_DIR)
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
_NO_CACHE_PATHS = {"/", "/index.html", "/sw.js", "/config.js", "/manifest.json", "/manifest.webmanifest"}
_HASHED_ASSET_RE = re.compile(r"^/assets/[\w.-]+-[A-Za-z0-9_-]{8}\.(?:js|css)$")


def _https_redirect_url(request: Request):
    """Trả về địa chỉ https nếu người dùng vào tên miền công khai bằng http:// qua Cloudflare.
    Trình duyệt chỉ cho dùng camera (quét FaceID) trên trang https, nên phải ép sang https.
    Truy cập trong mạng LAN (http://192.168.x.x:8000, localhost, trạm camera) không đi qua
    Cloudflare (không có header cf-ray) nên giữ nguyên."""
    if not request.headers.get("cf-ray"):
        return None
    visitor = request.headers.get("cf-visitor", "").replace(" ", "").lower()
    proto = request.headers.get("x-forwarded-proto", "").lower()
    if '"scheme":"http"' not in visitor and proto != "http":
        return None
    host = request.headers.get("host", "")
    if not host or not re.fullmatch(r"[A-Za-z0-9.-]+(:\d+)?", host):
        return None
    host = host.split(":", 1)[0]
    query = request.url.query
    return f"https://{host}{request.url.path}" + (f"?{query}" if query else "")


_DEFAULT_CSP = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src 'self' data: https://fonts.gstatic.com; "
    "img-src 'self' data: blob: https:; "
    "media-src 'self' blob: mediastream:; "
    + ("connect-src 'self' ws: wss: https: http://localhost:* http://127.0.0.1:*; " if APP_DEBUG else "connect-src 'self' ws: wss: https:; ")
    + "worker-src 'self' blob:; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'none'; "
    "form-action 'self'"
)


@app.middleware("http")
async def security_and_timing_middleware(request: Request, call_next):
    redirect_to = _https_redirect_url(request)
    if redirect_to:
        # 301 cho GET/HEAD; 308 giữ nguyên phương thức + nội dung cho POST/PUT...
        code = 301 if request.method in ("GET", "HEAD") else 308
        return RedirectResponse(redirect_to, status_code=code)

    # Giới hạn dung lượng request body ngay từ tầng HTTP để chống tấn công cạn kiệt RAM trên VPS
    cl_header = request.headers.get("content-length")
    if cl_header:
        try:
            content_len = int(cl_header)
        except ValueError:
            return JSONResponse({"detail": "Content-Length không hợp lệ."}, status_code=400)
        is_rules_upload = request.url.path.endswith("/ai-rules/upload-file")
        limit_mb = (MAX_RULES_FILE_MB + 5) if is_rules_upload else MAX_REQUEST_BODY_MB
        if content_len > limit_mb * 1024 * 1024:
            return JSONResponse(
                {"detail": f"Dung lượng dữ liệu tải lên vượt quá giới hạn an toàn ({limit_mb}MB)."},
                status_code=413,
            )

    start    = time.time()
    response = await call_next(request)
    is_https = is_https_request(request)
    response.headers["X-Process-Time-ms"] = f"{(time.time()-start)*1000:.1f}"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["X-Permitted-Cross-Domain-Policies"] = "none"
    response.headers["Permissions-Policy"] = "camera=(self), geolocation=(), microphone=(), payment=(), usb=()"
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    if "Cross-Origin-Resource-Policy" not in response.headers:
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    if "Content-Security-Policy" not in response.headers:
        response.headers["Content-Security-Policy"] = _DEFAULT_CSP
    if not APP_DEBUG or is_https:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    path = request.url.path
    if path.startswith("/api/v1/auth") or path.startswith("/api/v1/platform") or "/compliance/" in path:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    if path.startswith("/uploads/faces/") or path.startswith("/uploads/proofs/") or path.startswith("/uploads/test_proofs/"):
        # Ảnh sinh trắc học: không cho trình duyệt / proxy lưu cache dùng chung
        response.headers["Cache-Control"] = "private, no-store"

    # Trang web luôn mới nhất trên điện thoại học sinh:
    #  - HTML, sw.js, config.js, manifest: trình duyệt phải hỏi lại máy chủ mỗi lần mở
    #  - File JS/CSS có mã băm trong tên (index-AbC123.js): đổi tên mỗi lần build, lưu lâu được
    if "Cache-Control" not in response.headers:
        ctype = response.headers.get("content-type", "")
        if path in _NO_CACHE_PATHS or ctype.startswith("text/html"):
            response.headers["Cache-Control"] = "no-cache, must-revalidate"
        elif _HASHED_ASSET_RE.match(path):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"

    # Đồng bộ cookie HttpOnly `access_token` với token Bearer hợp lệ của trang web,
    # để thẻ <img src="/uploads/..."> (không gửi được header) vẫn được xác thực.
    # Cookie HttpOnly nên JavaScript (kể cả mã độc XSS) không đọc được.
    if path == "/api/v1/auth/logout":
        response.delete_cookie("access_token", path="/uploads")
        response.delete_cookie("access_token", path="/")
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
                        secure=is_https,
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
app.include_router(emulation.router)
app.include_router(trends.router)
app.include_router(assistant.router)
app.include_router(assistant.platform_router)

# ── Uploads (Default-Deny access guard + transparent AES-256-GCM decryption + sandbox CSP) ──
@app.get("/uploads/{file_path:path}")
async def serve_upload_file(file_path: str, request: Request):
    upload_root = UPLOAD_DIR.resolve()
    target = (upload_root / file_path).resolve()
    if not target.is_relative_to(upload_root) or not target.is_file():
        raise HTTPException(404, "Không tìm thấy tệp.")

    norm_rel = target.relative_to(upload_root).as_posix()
    authorize_upload(norm_rel, request)

    sec_headers = {
        "Content-Security-Policy": "default-src 'none'; sandbox",
        "X-Content-Type-Options": "nosniff",
        "Cross-Origin-Resource-Policy": "same-origin",
    }
    is_idcard = norm_rel.startswith("idcard_") or "/idcard_" in norm_rel
    is_report = norm_rel.startswith("reports/")
    if is_idcard or is_report:
        sec_headers["Cache-Control"] = "private, no-store"

    # Giải mã trên RAM nếu tệp nhạy cảm (ví dụ CCCD/idcard_*) được mã hóa AES-256-GCM trên đĩa VPS
    from app.core.crypto import is_encrypted_bytes, decrypt_bytes
    with open(target, "rb") as _fh:
        head = _fh.read(32)
    if is_idcard or is_encrypted_bytes(head):
        raw_data = target.read_bytes()
        plain_data = decrypt_bytes(raw_data)
        media_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        return Response(content=plain_data, media_type=media_type, headers=sec_headers)

    return FileResponse(target, headers=sec_headers)

# ── Frontend Web Static Files (All-in-One Serving) ──
FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend-web"
DIST_DIR = FRONTEND_DIR / "dist"
APP_DIR = FRONTEND_DIR / "app"
ASSETS_DIR = FRONTEND_DIR / "assets"

_ASSET_MIME_OVERRIDES = {
    ".js": "application/javascript",
    ".mjs": "application/javascript",
    ".css": "text/css",
    ".svg": "image/svg+xml",
    ".json": "application/json",
    ".webmanifest": "application/manifest+json",
    ".wasm": "application/wasm",
}


def _get_serve_dir() -> Path:
    if DIST_DIR.exists() and (DIST_DIR / "index.html").is_file():
        return DIST_DIR
    return FRONTEND_DIR


def _resolve_static_file(candidates: list[Path]) -> Path | None:
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def _resolve_asset_file(file_path: str) -> Path | None:
    rel = file_path.lstrip("/")
    if not rel:
        return None
    dist_assets = DIST_DIR / "assets"
    serve_dir = _get_serve_dir()
    is_shared_static = rel.startswith(("js/", "css/", "icons/"))
    if is_shared_static or serve_dir != DIST_DIR:
        candidates = [ASSETS_DIR, dist_assets]
    else:
        candidates = [dist_assets, ASSETS_DIR]
    for base in candidates:
        if not base.exists():
            continue
        base_resolved = base.resolve()
        target = (base_resolved / rel).resolve()
        if target.is_relative_to(base_resolved) and target.is_file():
            return target
    return None


# 1. Mount Dashboard Quản Trị Chuyên Sâu (/app/index.html)
_MOUNT_APP_DIR = APP_DIR if APP_DIR.exists() else (DIST_DIR / "app")
if _MOUNT_APP_DIR.exists():
    app.mount("/app", StaticFiles(directory=str(_MOUNT_APP_DIR), html=True), name="dashboard_app")

SERVE_DIR = _get_serve_dir()


@app.api_route("/assets/{file_path:path}", methods=["GET", "HEAD"])
async def serve_assets(file_path: str):
    target = _resolve_asset_file(file_path)
    if not target:
        raise HTTPException(404, "Asset not found")
    suffix = target.suffix.lower()
    media_type = _ASSET_MIME_OVERRIDES.get(suffix) or mimetypes.guess_type(target.name)[0] or "application/octet-stream"
    return FileResponse(target, media_type=media_type)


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
    cfg = _resolve_static_file([FRONTEND_DIR / "config.js", DIST_DIR / "config.js"])
    if cfg:
        return FileResponse(cfg, media_type="application/javascript")
    raise HTTPException(404, "config.js not found")


@app.get("/sw.js")
async def serve_sw_js():
    sw = _resolve_static_file([FRONTEND_DIR / "sw.js", DIST_DIR / "sw.js"])
    if sw:
        return FileResponse(sw, media_type="application/javascript")
    raise HTTPException(404, "sw.js not found")


@app.get("/manifest.json")
async def serve_manifest_json():
    m = _resolve_static_file([FRONTEND_DIR / "manifest.json", DIST_DIR / "manifest.json"])
    if m:
        return FileResponse(m, media_type="application/manifest+json")
    raise HTTPException(404, "manifest not found")


@app.get("/manifest.webmanifest")
async def serve_manifest_webmanifest():
    m = _resolve_static_file([
        FRONTEND_DIR / "manifest.webmanifest",
        FRONTEND_DIR / "manifest.json",
        DIST_DIR / "manifest.webmanifest",
        DIST_DIR / "manifest.json",
    ])
    if m:
        return FileResponse(m, media_type="application/manifest+json")
    raise HTTPException(404, "manifest not found")


@app.get("/")
@app.get("/index.html")
async def root(request: Request):
    serve_dir = _get_serve_dir()
    index_file = serve_dir / "index.html"
    if request.url.path == "/index.html" and index_file.is_file():
        return FileResponse(index_file, media_type="text/html")
    accept = request.headers.get("accept", "")
    if "text/html" in accept and index_file.is_file():
        return FileResponse(index_file, media_type="text/html")
    return {
        "service": APP_TITLE,
        "version": APP_VERSION,
        "status": "running",
        "docs": "/docs",
    }


# 3. Mount Trang Chủ Web SPA
if SERVE_DIR.exists():
    app.mount("/", StaticFiles(directory=str(SERVE_DIR), html=True), name="frontend")

