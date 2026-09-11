"""
app/routers/cameras.py — Camera station & RTSP / Webcam management (ADMIN / HEADMASTER)
GET    /api/v1/s/{school_id}/cameras
POST   /api/v1/s/{school_id}/cameras
DELETE /api/v1/s/{school_id}/cameras/{id}
GET    /api/v1/s/{school_id}/cameras/{id}/edge-config
POST   /api/v1/s/{school_id}/cameras/{id}/ping  — Edge heartbeat
"""
import secrets, logging
from fastapi import APIRouter, HTTPException, Depends, Query, Header
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
import httpx

from app.database import get_db
from app.core.deps import get_current_user, require_role
from app.core.security import decode_access_token

router = APIRouter(prefix="/api/v1/s/{school_id}/cameras", tags=["Cameras"])
log    = logging.getLogger("stem.cameras")


class CreateCamera(BaseModel):
    name:          Optional[str] = None
    location:      Optional[str] = None
    stream_type:   str = "WEBCAM"   # WEBCAM | RTSP | HTTP_CAM
    stream_url:    str = "0"        # "0", "1", "rtsp://...", "http://..."
    uniform_check: bool = True      # Bật/tắt nhận diện đồng phục


class UpdateCamera(BaseModel):
    name:          Optional[str] = None
    location:      Optional[str] = None
    stream_type:   Optional[str] = None   # WEBCAM | RTSP | HTTP_CAM
    stream_url:    Optional[str] = None   # "0", "1", "rtsp://...", "http://..."
    uniform_check: Optional[bool] = None  # Bật/tắt nhận diện đồng phục


class ToggleUniformRequest(BaseModel):
    enabled: Optional[bool] = None


class CameraPing(BaseModel):
    secret_key: Optional[str] = None



def sync_camera_to_edge_conf(school_id: int, camera_id: int, cam_data: dict) -> bool:
    """
    Tự động đồng bộ cấu hình trạm camera mới nhất vào file edge/data/camera.conf.
    Giúp trạm camera AI cục bộ nhận cấu hình ngay lập tức khi Admin bấm Save trên Web.
    """
    try:
        from pathlib import Path
        edge_data_dir = Path(__file__).resolve().parent.parent.parent.parent / "edge" / "data"
        edge_data_dir.mkdir(parents=True, exist_ok=True)
        conf_path = edge_data_dir / "camera.conf"

        stream_val = str(cam_data.get("stream_url", "0")).strip().strip('"\'')
        cam_name = str(cam_data.get("name", f"Camera {camera_id}")).strip().strip('"\'')
        location = str(cam_data.get("location", "Cổng")).strip().strip('"\'')
        stream_type = str(cam_data.get("stream_type", "WEBCAM")).strip().strip('"\'')
        secret_key = str(cam_data.get("secret_key", "")).strip().strip('"\'')
        u_check = bool(cam_data.get("uniform_check", 1))

        content = f"""# Cấu hình trạm Camera AI Cổng Trường (EduSAMS Edge)
# Tự động đồng bộ từ Web Dashboard khi Lưu
[camera]
school_id     = {school_id}
camera_id     = {camera_id}
camera_name   = {cam_name}
location      = {location}
stream_type   = {stream_type}
stream_url    = {stream_val}
secret_key    = {secret_key}
server_url    = http://localhost:8000
uniform_check = {'true' if u_check else 'false'}
"""
        with open(conf_path, "w", encoding="utf-8") as f:
            f.write(content)
        log.info(f"[CAMERA] Đã tự động đồng bộ cấu hình vào {conf_path} (Trạm #{camera_id})")
        return True
    except Exception as ex:
        log.warning(f"[CAMERA] Không thể ghi file cấu hình edge/data/camera.conf: {ex}")
        return False


def _check_scope(school_id: int, current: dict):
    if current.get("role") in ("ADMIN", "PLATFORM_ADMIN"):
        return
    if current.get("school_id") != school_id:
        raise HTTPException(403, "Không thuộc trường này.")


@router.get("")
async def list_cameras(school_id: int, current: dict = Depends(require_role("HEADMASTER", "INSPECTOR", "ADMIN"))):
    _check_scope(school_id, current)
    conn = get_db()
    try:
        rows = conn.execute(
            """SELECT id, camera_num, name, location, stream_type, stream_url, uniform_check, status, last_ping_at, created_at 
               FROM camera_stations WHERE school_id=? ORDER BY camera_num ASC, id ASC""",
            (school_id,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.post("")
async def create_camera(school_id: int, req: CreateCamera, current: dict = Depends(require_role("HEADMASTER", "ADMIN"))):
    _check_scope(school_id, current)
    conn = get_db()
    try:
        # Calculate next camera number atomically using MAX (H-1)
        cur_max = conn.execute("SELECT COALESCE(MAX(camera_num), 0) FROM camera_stations WHERE school_id=?", (school_id,)).fetchone()[0]
        camera_num = cur_max + 1
        
        name = req.name.strip() if req.name and req.name.strip() else f"Camera {camera_num}"
        location = req.location.strip() if req.location and req.location.strip() else f"Cổng {camera_num}"
        stream_type = req.stream_type.upper() if req.stream_type else "WEBCAM"
        stream_url = req.stream_url.strip() if req.stream_url else "0"
        u_check = 1 if req.uniform_check else 0

        secret_key = secrets.token_urlsafe(24)
        conn.execute(
            """INSERT INTO camera_stations (school_id, camera_num, name, location, stream_type, stream_url, secret_key, status, uniform_check)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (school_id, camera_num, name, location, stream_type, stream_url, secret_key, "OFFLINE", u_check)
        )
        conn.commit()
        camera_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

        # 1. Config INI cho Raspberry Pi (/etc/stem_camera.conf)
        pi_conf = f"""# Cấu hình Raspberry Pi (/etc/stem_camera.conf)
[camera]
school_id   = {school_id}
camera_id   = {camera_id}
camera_name = {name}
secret_key  = {secret_key}
stream_type = {stream_type}
stream_url  = {stream_url}
server_url  = http://localhost:8000
"""

        # 2. Config Python cho edge/config.py (chạy trên Raspberry Pi hoặc Laptop/PC)
        edge_cfg_code = f"""# Cấu hình nạp vào edge/config.py (Chạy trên Raspberry Pi hoặc Laptop):
SCHOOL_ID       = {school_id}
CAMERA_ID       = {camera_id}
CAMERA_NAME     = "{name}"
CAMERA_LOCATION = "{location}"
STREAM_TYPE     = "{stream_type}"
# Nếu dùng Webcam / USB Cam trên Pi/Laptop: 0 hoặc 1 | Nếu RTSP: "rtsp://..."
CAMERA_INDEX    = {f'"{stream_url}"' if not stream_url.isdigit() else int(stream_url)}
CAMERA_SECRET   = "{secret_key}"
SERVER_API_URL  = "http://localhost:8000"
"""

        sync_camera_to_edge_conf(school_id, camera_id, {
            "name": name,
            "location": location,
            "stream_type": stream_type,
            "stream_url": stream_url,
            "secret_key": secret_key
        })

        return {
            "status": "success",
            "message": f"Đã khởi tạo thành công '{name}' ({stream_type})!",
            "camera_id": camera_id,
            "camera_num": camera_num,
            "name": name,
            "location": location,
            "stream_type": stream_type,
            "stream_url": stream_url,
            "secret_key": secret_key,
            "raspberry_pi_conf": pi_conf,
            "edge_config_snippet": edge_cfg_code
        }
    finally:
        conn.close()


@router.get("/{camera_id}/edge-config")
async def get_edge_config(school_id: int, camera_id: int, current: dict = Depends(require_role("HEADMASTER", "ADMIN"))):
    _check_scope(school_id, current)
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM camera_stations WHERE id=? AND school_id=?", (camera_id, school_id)).fetchone()
        if not row:
            raise HTTPException(404, "Không tìm thấy camera.")
        c = dict(row)
        stream_val = c.get("stream_url", "0")
        
        u_bool = bool(c.get("uniform_check", 1))
        pi_conf = f"""# Cấu hình Raspberry Pi (/etc/stem_camera.conf)
[camera]
school_id     = {school_id}
camera_id     = {c['id']}
camera_name   = {c['name']}
secret_key    = {c['secret_key']}
stream_type   = {c.get('stream_type','WEBCAM')}
stream_url    = {stream_val}
server_url    = http://localhost:8000
uniform_check = {'true' if u_bool else 'false'}
"""

        edge_cfg_code = f"""# Cấu hình nạp vào edge/config.py (Chạy trên Raspberry Pi hoặc Laptop):
SCHOOL_ID            = {school_id}
CAMERA_ID            = {c['id']}
CAMERA_NAME          = "{c['name']}"
CAMERA_LOCATION      = "{c.get('location','')}"
STREAM_TYPE          = "{c.get('stream_type','WEBCAM')}"
CAMERA_INDEX         = {f'"{stream_val}"' if not stream_val.isdigit() else int(stream_val)}
CAMERA_SECRET        = "{c['secret_key']}"
SERVER_API_URL       = "http://localhost:8000"
UNIFORM_CHECK_ENABLE = {u_bool}
"""
        return {
            "status": "success",
            "camera": c,
            "secret_key": c["secret_key"],
            "raspberry_pi_conf": pi_conf,
            "edge_config_snippet": edge_cfg_code
        }
    finally:
        conn.close()


@router.put("/{camera_id}")
async def update_camera(
    school_id: int,
    camera_id: int,
    req: UpdateCamera,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """Cập nhật cấu hình camera (Tên, Vị trí, Loại luồng, RTSP URL, Bật/Tắt đồng phục) từ Web Dashboard."""
    _check_scope(school_id, current)
    conn = get_db()
    try:
        cam = conn.execute("SELECT * FROM camera_stations WHERE id=? AND school_id=?", (camera_id, school_id)).fetchone()
        if not cam:
            raise HTTPException(404, "Không tìm thấy trạm camera.")

        updates = []
        params = []
        if req.name is not None:
            updates.append("name=?")
            params.append(req.name.strip())
        if req.location is not None:
            updates.append("location=?")
            params.append(req.location.strip())
        if req.stream_type is not None:
            updates.append("stream_type=?")
            params.append(req.stream_type.upper())
        if req.stream_url is not None:
            updates.append("stream_url=?")
            params.append(req.stream_url.strip())
        if req.uniform_check is not None:
            updates.append("uniform_check=?")
            params.append(1 if req.uniform_check else 0)

        if updates:
            params.extend([camera_id, school_id])
            conn.execute(f"UPDATE camera_stations SET {', '.join(updates)} WHERE id=? AND school_id=?", params)
            conn.commit()

        updated = conn.execute("SELECT * FROM camera_stations WHERE id=?", (camera_id,)).fetchone()
        log.info(f"[CAMERA] Cập nhật camera #{camera_id}: stream_url={updated['stream_url']}, stream_type={updated['stream_type']}, uniform_check={updated['uniform_check']}")
        
        # Tự động đồng bộ file cấu hình cho trạm camera AI cục bộ
        sync_camera_to_edge_conf(school_id, camera_id, dict(updated))

        return {
            "status": "success",
            "message": f"Đã cập nhật cấu hình trạm camera '{updated['name']}' thành công! Trạm camera cục bộ đã nhận cấu hình.",
            "camera": dict(updated)
        }
    finally:
        conn.close()


@router.post("/{camera_id}/toggle-uniform")
async def toggle_camera_uniform(
    school_id: int,
    camera_id: int,
    req: Optional[ToggleUniformRequest] = None,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """Bật/tắt nhanh tính năng nhận diện trang phục cho trạm camera này."""
    _check_scope(school_id, current)
    conn = get_db()
    try:
        cam = conn.execute("SELECT * FROM camera_stations WHERE id=? AND school_id=?", (camera_id, school_id)).fetchone()
        if not cam:
            raise HTTPException(404, "Không tìm thấy trạm camera.")

        current_val = bool(cam["uniform_check"]) if cam["uniform_check"] is not None else True
        new_val = not current_val if (req is None or req.enabled is None) else bool(req.enabled)

        conn.execute("UPDATE camera_stations SET uniform_check=? WHERE id=? AND school_id=?", (1 if new_val else 0, camera_id, school_id))
        conn.commit()

        updated = conn.execute("SELECT * FROM camera_stations WHERE id=?", (camera_id,)).fetchone()
        sync_camera_to_edge_conf(school_id, camera_id, dict(updated))

        state_str = "BẬT" if new_val else "TẮT"
        log.info(f"[CAMERA] {state_str} nhận diện trang phục cho camera #{camera_id} ({updated['name']})")

        return {
            "status": "success",
            "uniform_check": new_val,
            "message": f"Đã {state_str} nhận diện trang phục cho '{updated['name']}'!",
            "camera": dict(updated)
        }
    finally:
        conn.close()


@router.post("/{camera_id}/apply-local")
async def apply_camera_to_local(
    school_id: int,
    camera_id: int,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """Áp dụng cấu hình trạm camera này trực tiếp vào trạm Camera AI cục bộ (edge/data/camera.conf)."""
    _check_scope(school_id, current)
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM camera_stations WHERE id=? AND school_id=?", (camera_id, school_id)).fetchone()
        if not row:
            raise HTTPException(404, "Không tìm thấy trạm camera.")
        cam = dict(row)
        ok = sync_camera_to_edge_conf(school_id, camera_id, cam)
        if not ok:
            raise HTTPException(500, "Không thể ghi cấu hình vào edge/data/camera.conf")
        return {
            "status": "success",
            "message": f"Đã áp dụng cấu hình '{cam['name']}' vào trạm Camera AI cục bộ thành công! Trạm camera sẽ tự động đồng bộ học sinh và luồng hình ảnh.",
            "camera": cam
        }
    finally:
        conn.close()


@router.delete("/{camera_id}")
async def delete_camera(school_id: int, camera_id: int, current: dict = Depends(require_role("HEADMASTER", "ADMIN"))):
    _check_scope(school_id, current)
    conn = get_db()
    try:
        row = conn.execute("SELECT id FROM camera_stations WHERE id=? AND school_id=?", (camera_id, school_id)).fetchone()
        if not row:
            raise HTTPException(404, "Không tìm thấy trạm camera.")
        conn.execute("DELETE FROM camera_stations WHERE id=?", (camera_id,))
        conn.commit()
        return {"status": "success", "message": "Đã xóa trạm camera."}
    finally:
        conn.close()


@router.get("/{camera_id}/runtime-config")
async def get_camera_runtime_config(
    school_id: int,
    camera_id: int,
    secret_key: Optional[str] = Query(None)
):
    """
    Zero-Touch Cloud Config Sync:
    Trạm Camera AI (Raspberry Pi/Laptop) tự động lấy URL luồng RTSP và cấu hình mới nhất
    từ máy chủ web khi bật lên hoặc khi admin sửa trên web, không cần cấu hình thủ công.
    """
    if not secret_key:
        raise HTTPException(400, "Thiếu secret_key của trạm camera.")

    conn = get_db()
    try:
        cam = conn.execute(
            "SELECT id, camera_num, name, location, stream_type, stream_url, status FROM camera_stations WHERE id=? AND school_id=? AND secret_key=?",
            (camera_id, school_id, secret_key.strip())
        ).fetchone()
        if not cam:
            raise HTTPException(403, "Secret key hoặc ID trạm camera không hợp lệ.")

        return {
            "status": "success",
            "camera_id": cam["id"],
            "camera_num": cam["camera_num"],
            "name": cam["name"],
            "location": cam["location"],
            "stream_type": cam["stream_type"],
            "stream_url": cam["stream_url"],
            "status": cam["status"]
        }
    finally:
        conn.close()


@router.post("/{camera_id}/ping")
async def camera_ping(
    school_id: int,
    camera_id: int,
    req: Optional[CameraPing] = None,
    secret_key: Optional[str] = None
):
    """
    Heartbeat from Laptop Edge or Raspberry Pi.
    Secret key được truyền an toàn trong JSON body (H-3). Hỗ trợ fallback query param cho legacy clients.
    Trả về cấu hình luồng mới nhất để trạm AI tự động chuyển đổi luồng khi admin sửa trên web.
    """
    key = (req.secret_key if req and req.secret_key else None) or secret_key
    if not key:
        raise HTTPException(400, "Thiếu secret_key của trạm camera.")

    conn = get_db()
    try:
        row = conn.execute(
            "SELECT id, name, stream_type, stream_url FROM camera_stations WHERE id=? AND school_id=? AND secret_key=?",
            (camera_id, school_id, key)
        ).fetchone()
        if not row:
            raise HTTPException(403, "Secret key không hợp lệ.")
        conn.execute(
            "UPDATE camera_stations SET status='ONLINE', last_ping_at=datetime('now','localtime') WHERE id=?",
            (camera_id,)
        )
        conn.commit()
        return {
            "status": "ok",
            "message": "Ping received.",
            "stream_url": row["stream_url"],
            "stream_type": row["stream_type"],
            "camera_name": row["name"]
        }
    finally:
        conn.close()



@router.get("/{camera_id}/students")
async def camera_get_students(
    school_id: int,
    camera_id: int,
    secret_key: Optional[str] = Query(None)
):
    """
    Edge Camera Station Roster Sync:
    Cho phép trạm camera (Raspberry Pi/Laptop) đồng bộ danh sách học sinh từ Cloud Server
    bằng secret_key mà không cần thông qua Google Sheets.
    """
    if not secret_key:
        raise HTTPException(400, "Thiếu secret_key của trạm camera.")

    conn = get_db()
    try:
        station = conn.execute(
            "SELECT id FROM camera_stations WHERE id=? AND school_id=? AND secret_key=?",
            (camera_id, school_id, secret_key)
        ).fetchone()
        if not station:
            raise HTTPException(403, "Secret key không hợp lệ.")

        rows = conn.execute("""
            SELECT s.id, s.student_code, s.full_name, s.qr_token, s.face_photo_url, c.name as class_name
            FROM students s
            LEFT JOIN classes c ON s.class_id = c.id
            WHERE s.school_id=? AND s.is_active=1 AND s.is_deleted=0
            ORDER BY s.student_code ASC
        """, (school_id,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.get("/{camera_id}/live-stream")
async def camera_live_stream(
    school_id: int,
    camera_id: int,
    token: Optional[str] = Query(None),
    authorization: str = Header(default=""),
):
    """
    Proxy an toàn luồng video MJPEG từ Trạm Camera AI (edge/main.py trên cổng 8080)
    sang luồng HTTPS của hệ thống Web, tránh hoàn toàn lỗi Mixed Content và cho phép
    xem video trực tiếp trên cả điện thoại, máy tính bảng từ xa.
    """
    jwt_token = token
    if not jwt_token and authorization.startswith("Bearer "):
        jwt_token = authorization.removeprefix("Bearer ").strip()

    claims = decode_access_token(jwt_token) if jwt_token else None
    if not claims:
        raise HTTPException(status_code=401, detail="Vui lòng đăng nhập để xem luồng camera.")

    role = claims.get("role", "")
    allowed = ("ADMIN", "PLATFORM_ADMIN", "HEADMASTER", "INSPECTOR", "TEACHER")
    if role not in allowed:
        raise HTTPException(status_code=403, detail="Bạn không có quyền xem trực tiếp camera.")
    if role not in ("ADMIN", "PLATFORM_ADMIN") and claims.get("school_id") != school_id:
        raise HTTPException(status_code=403, detail="Không thuộc trường này.")

    conn = get_db()
    try:
        cam = conn.execute(
            "SELECT stream_type, stream_url FROM camera_stations WHERE id=? AND school_id=?",
            (camera_id, school_id)
        ).fetchone()
        if not cam:
            cam = conn.execute(
                "SELECT stream_type, stream_url FROM camera_stations WHERE school_id=? LIMIT 1",
                (school_id,)
            ).fetchone()
    finally:
        conn.close()

    # Determine stream source URL
    stream_url = "http://127.0.0.1:8080/stream"
    if cam:
        st_url = str(cam["stream_url"] or "").strip()
        if st_url.startswith("http://") or st_url.startswith("https://"):
            stream_url = st_url

    # Probe if target stream server is alive
    try:
        async with httpx.AsyncClient(timeout=2.0) as probe_client:
            probe_res = await probe_client.get("http://127.0.0.1:8080/")
            if probe_res.status_code not in (200, 301, 302):
                raise HTTPException(status_code=503, detail="Trạm camera AI chưa sẵn sàng.")
    except (httpx.ConnectError, httpx.TimeoutException):
        raise HTTPException(status_code=503, detail="Chưa kết nối được trạm camera AI tại cổng 8080. Vui lòng đảm bảo edge/main.py đang chạy.")

    async def stream_generator():
        client = httpx.AsyncClient(timeout=None)
        try:
            async with client.stream("GET", stream_url) as resp:
                if resp.status_code == 200:
                    async for chunk in resp.aiter_raw():
                        yield chunk
        except Exception as e:
            log.info(f"Client closed live stream: {e}")
        finally:
            await client.aclose()

    return StreamingResponse(
        stream_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0",
            "X-Accel-Buffering": "no",
            "Access-Control-Allow-Origin": "*",
        }
    )

