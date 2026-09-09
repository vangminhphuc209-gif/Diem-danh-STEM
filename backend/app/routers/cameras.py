"""
app/routers/cameras.py — Camera station & RTSP / Webcam management (ADMIN / HEADMASTER)
GET    /api/v1/s/{school_id}/cameras
POST   /api/v1/s/{school_id}/cameras
DELETE /api/v1/s/{school_id}/cameras/{id}
GET    /api/v1/s/{school_id}/cameras/{id}/edge-config
POST   /api/v1/s/{school_id}/cameras/{id}/ping  — Edge heartbeat
"""
import secrets, logging
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.core.deps import get_current_user, require_role

router = APIRouter(prefix="/api/v1/s/{school_id}/cameras", tags=["Cameras"])
log    = logging.getLogger("stem.cameras")


class CreateCamera(BaseModel):
    name:        Optional[str] = None
    location:    Optional[str] = None
    stream_type: str = "WEBCAM"   # WEBCAM | RTSP | HTTP_CAM
    stream_url:  str = "0"        # "0", "1", "rtsp://...", "http://..."


class CameraPing(BaseModel):
    secret_key: Optional[str] = None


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
            """SELECT id, camera_num, name, location, stream_type, stream_url, status, last_ping_at, created_at 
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

        secret_key = secrets.token_urlsafe(24)
        conn.execute(
            """INSERT INTO camera_stations (school_id, camera_num, name, location, stream_type, stream_url, secret_key, status)
               VALUES (?,?,?,?,?,?,?,?)""",
            (school_id, camera_num, name, location, stream_type, stream_url, secret_key, "OFFLINE")
        )
        conn.commit()
        camera_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

        # 1. Config INI cho Raspberry Pi (/etc/stem_camera.conf)
        pi_conf = f"""# Cấu hình Raspberry Pi (/etc/stem_camera.conf)
[camera]
school_id   = {school_id}
camera_id   = {camera_id}
camera_name = "{name}"
secret_key  = "{secret_key}"
stream_type = "{stream_type}"
stream_url  = "{stream_url}"
server_url  = "http://localhost:8000"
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
        
        pi_conf = f"""# Cấu hình Raspberry Pi (/etc/stem_camera.conf)
[camera]
school_id   = {school_id}
camera_id   = {c['id']}
camera_name = "{c['name']}"
secret_key  = "{c['secret_key']}"
stream_type = "{c.get('stream_type','WEBCAM')}"
stream_url  = "{stream_val}"
server_url  = "http://localhost:8000"
"""

        edge_cfg_code = f"""# Cấu hình nạp vào edge/config.py (Chạy trên Raspberry Pi hoặc Laptop):
SCHOOL_ID       = {school_id}
CAMERA_ID       = {c['id']}
CAMERA_NAME     = "{c['name']}"
CAMERA_LOCATION = "{c.get('location','')}"
STREAM_TYPE     = "{c.get('stream_type','WEBCAM')}"
CAMERA_INDEX    = {f'"{stream_val}"' if not stream_val.isdigit() else int(stream_val)}
CAMERA_SECRET   = "{c['secret_key']}"
SERVER_API_URL  = "http://localhost:8000"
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
    """
    key = (req.secret_key if req and req.secret_key else None) or secret_key
    if not key:
        raise HTTPException(400, "Thiếu secret_key của trạm camera.")

    conn = get_db()
    try:
        row = conn.execute(
            "SELECT id FROM camera_stations WHERE id=? AND school_id=? AND secret_key=?",
            (camera_id, school_id, key)
        ).fetchone()
        if not row:
            raise HTTPException(403, "Secret key không hợp lệ.")
        conn.execute(
            "UPDATE camera_stations SET status='ONLINE', last_ping_at=datetime('now','localtime') WHERE id=?",
            (camera_id,)
        )
        conn.commit()
        return {"status": "ok", "message": "Ping received."}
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
