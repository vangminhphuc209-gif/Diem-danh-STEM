"""
app/routers/cameras.py — Camera station & RTSP / Webcam management (ADMIN / HEADMASTER)
Đã được module hóa sạch sẽ:
- Dịch vụ quản trị DB & Đồng bộ Edge : app.services.camera_service.CameraService
- Dịch vụ Streaming & WebSocket Relay: app.services.camera_stream_service.CameraStreamService
"""
import logging
import sys
from pathlib import Path
from typing import Optional, List, Dict, Any

_PROJ_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(_PROJ_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJ_ROOT))

from fastapi import APIRouter, HTTPException, Depends, Query, Header, WebSocket
from fastapi.responses import StreamingResponse, Response
from pydantic import BaseModel

from app.core.deps import require_role
from app.core.security import decode_access_token
from app.services.camera_service import CameraService
from app.services.camera_stream_service import CameraStreamService

# Export lại các hàm tiện ích để tương thích ngược hoàn toàn
sync_camera_to_edge_conf = CameraService.sync_camera_to_edge_conf
sync_all_cameras_to_edge_conf = CameraService.sync_all_cameras_to_edge_conf

router = APIRouter(prefix="/api/v1/s/{school_id}/cameras", tags=["Cameras"])
log = logging.getLogger("stem.cameras")


# ─── Pydantic DTO Schemas ────────────────────────────────────────────────────

class CreateCamera(BaseModel):
    name:          Optional[str] = None
    location:      Optional[str] = None
    stream_type:   str = "WEBCAM"   # WEBCAM | RTSP | HTTP_CAM
    stream_url:    str = "0"        # "0", "1", "rtsp://...", "http://..."
    uniform_check: bool = True      # Bật/tắt nhận diện đồng phục
    direction:     str = "IN"       # IN | OUT | BIDIRECTIONAL


class UpdateCamera(BaseModel):
    name:          Optional[str] = None
    location:      Optional[str] = None
    stream_type:   Optional[str] = None
    stream_url:    Optional[str] = None
    uniform_check: Optional[bool] = None
    direction:     Optional[str] = None


class ToggleUniformRequest(BaseModel):
    enabled: Optional[bool] = None


class CameraPing(BaseModel):
    secret_key: Optional[str] = None


class TestConnectionRequest(BaseModel):
    stream_url: Optional[str] = None


def _check_scope(school_id: int, current: dict):
    if current.get("role") in ("ADMIN", "PLATFORM_ADMIN"):
        return
    if current.get("school_id") != school_id:
        raise HTTPException(403, "Không thuộc quyền quản lý của trường này.")


# ─── 1. Quản lý CRUD Trạm Camera ─────────────────────────────────────────────

@router.get("")
async def list_cameras(
    school_id: int,
    current: dict = Depends(require_role("HEADMASTER", "INSPECTOR", "ADMIN"))
):
    """Lấy danh sách tất cả các trạm camera của trường."""
    _check_scope(school_id, current)
    return CameraService.list_cameras(school_id)


@router.post("")
async def create_camera(
    school_id: int,
    req: CreateCamera,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """Thêm trạm camera mới và tự động sinh cấu hình."""
    _check_scope(school_id, current)
    return CameraService.create_camera(
        school_id=school_id,
        name=req.name,
        location=req.location,
        stream_type=req.stream_type,
        stream_url=req.stream_url,
        uniform_check=req.uniform_check,
        direction=req.direction
    )


@router.put("/{camera_id}")
async def update_camera(
    school_id: int,
    camera_id: int,
    req: UpdateCamera,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """Cập nhật thông tin cấu hình trạm camera."""
    _check_scope(school_id, current)
    return CameraService.update_camera(school_id, camera_id, req.dict())


@router.delete("/{camera_id}")
async def delete_camera(
    school_id: int,
    camera_id: int,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """
    Xóa trạm camera an toàn:
    Tự động gỡ liên kết trong attendance_logs để chống lỗi Foreign Key Constraint
    và giữ nguyên 100% dữ liệu điểm danh của học sinh.
    """
    _check_scope(school_id, current)
    return CameraService.delete_camera(school_id, camera_id)


@router.post("/{camera_id}/toggle-uniform")
async def toggle_uniform_check(
    school_id: int,
    camera_id: int,
    req: Optional[ToggleUniformRequest] = None,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """Bật/tắt tính năng kiểm tra đồng phục cho trạm camera."""
    _check_scope(school_id, current)
    enabled = req.enabled if req else None
    return CameraService.toggle_uniform_check(school_id, camera_id, enabled)


# ─── 2. Cấu hình & Đồng bộ Edge Client ────────────────────────────────────────

@router.get("/{camera_id}/edge-config")
async def get_edge_config(
    school_id: int,
    camera_id: int,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """Lấy đoạn mã cấu hình Python và INI cho máy trạm Raspberry Pi / Laptop."""
    _check_scope(school_id, current)
    cam = CameraService.get_camera_by_id(school_id, camera_id)
    if not cam:
        raise HTTPException(404, "Không tìm thấy camera.")

    stream_val = cam["stream_url"]
    cam_index_val = f'"{stream_val}"' if not str(stream_val).isdigit() else int(stream_val)
    pi_conf = f"""[camera]
school_id   = {school_id}
camera_id   = {camera_id}
camera_name = {cam['name']}
secret_key  = {cam['secret_key']}
stream_type = {cam['stream_type']}
stream_url  = {stream_val}
server_url  = http://localhost:8000
"""
    edge_code = f"""SCHOOL_ID       = {school_id}
CAMERA_ID       = {camera_id}
CAMERA_NAME     = "{cam['name']}"
CAMERA_LOCATION = "{cam['location'] or 'Cổng'}"
STREAM_TYPE     = "{cam['stream_type']}"
CAMERA_INDEX    = {cam_index_val}
CAMERA_SECRET   = "{cam['secret_key']}"
SERVER_API_URL  = "http://localhost:8000"
"""
    return {
        "status": "success",
        "camera_id": camera_id,
        "raspberry_pi_conf": pi_conf,
        "edge_config_snippet": edge_code,
        "camera": cam
    }


@router.post("/{camera_id}/apply-local")
async def apply_local_camera(
    school_id: int,
    camera_id: int,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """Lập tức đồng bộ cấu hình camera này vào file cục bộ edge/data/camera.conf."""
    _check_scope(school_id, current)
    cam = CameraService.get_camera_by_id(school_id, camera_id)
    if not cam:
        raise HTTPException(404, "Không tìm thấy camera.")

    ok = CameraService.sync_camera_to_edge_conf(school_id, camera_id, cam)
    CameraService.sync_all_cameras_to_edge_conf(school_id)
    if not ok:
        raise HTTPException(500, "Không thể ghi cấu hình vào edge/data/camera.conf.")

    return {
        "status": "success",
        "message": f"Đã áp dụng trạm '{cam['name']}' vào hệ thống camera cục bộ!",
        "camera": cam
    }


@router.get("/{camera_id}/runtime-config")
async def get_runtime_config(
    school_id: int,
    camera_id: int,
    secret_key: Optional[str] = Query(None)
):
    """Trạm camera Edge đọc cấu hình runtime động khi khởi động."""
    if not secret_key:
        raise HTTPException(400, "Thiếu secret_key.")
    cam = CameraService.get_camera_by_id(school_id, camera_id)
    if not cam:
        raise HTTPException(404, "Không tìm thấy trạm camera.")
    if cam["secret_key"] != secret_key:
        raise HTTPException(403, "Secret key không hợp lệ.")

    return {
        "status": "success",
        "school_id": school_id,
        "camera_id": camera_id,
        "camera_name": cam["name"],
        "stream_type": cam["stream_type"],
        "stream_url": cam["stream_url"],
        "uniform_check": bool(cam.get("uniform_check", 1))
    }


@router.post("/{camera_id}/ping")
async def camera_ping(
    school_id: int,
    camera_id: int,
    req: Optional[CameraPing] = None
):
    """Nhận nhịp tim (Heartbeat) định kỳ từ trạm camera Edge."""
    s_key = req.secret_key if req else None
    return CameraService.ping_camera(school_id, camera_id, s_key)


@router.get("/{camera_id}/students")
async def camera_get_students(
    school_id: int,
    camera_id: int,
    secret_key: Optional[str] = Query(None)
):
    """Đồng bộ danh bạ học sinh về máy trạm Edge."""
    return CameraService.get_students_for_camera(school_id, camera_id, secret_key or "")


# ─── 2.1. Tự Động Xuất Bản Tailscale HTTPS ──────────────────────────────────

@router.get("/tailscale-status")
async def get_tailscale_status(
    school_id: int,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN", "INSPECTOR"))
):
    """Lấy trạng thái kết nối daemon Tailscale và cấu hình Funnel HTTPS."""
    _check_scope(school_id, current)
    from app.services.tailscale_service import TailscaleService
    return TailscaleService.get_status()


@router.post("/{camera_id}/publish-tailscale")
async def publish_camera_tailscale(
    school_id: int,
    camera_id: int,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """Kích hoạt và xuất bản luồng camera sang link HTTPS Tailscale Funnel."""
    _check_scope(school_id, current)
    cam = CameraService.get_camera_by_id(school_id, camera_id)
    if not cam:
        raise HTTPException(404, "Không tìm thấy camera.")
    from app.services.tailscale_service import TailscaleService
    return TailscaleService.auto_publish_camera(school_id, camera_id, stream_url=cam.get("stream_url"))


@router.post("/tailscale/enable-funnel")
async def enable_tailscale_funnel(
    school_id: int,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """Kích hoạt Tailscale Funnel trên cổng 8000 để mở HTTPS toàn cầu."""
    _check_scope(school_id, current)
    from app.services.tailscale_service import TailscaleService
    return TailscaleService.ensure_funnel(port=8000)


# ─── 3. Quét Mạng & Tự Động Sửa IP Camera ────────────────────────────────────

@router.post("/discover")
async def discover_lan_cameras(
    school_id: int,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """Quét toàn bộ mạng LAN tìm camera IP (RTSP/ONVIF)."""
    _check_scope(school_id, current)
    try:
        from edge.net_discovery import discover_cameras, get_local_network_info
        return {
            "status": "success",
            "local_network": get_local_network_info(),
            "cameras": discover_cameras(timeout_per_ip=0.8),
        }
    except Exception as e:
        log.error(f"[CAM DISCOVERY] Lỗi: {e}")
        raise HTTPException(500, f"Lỗi khi quét mạng LAN: {str(e)}")


@router.post("/{camera_id}/test-connection")
async def test_camera_connection(
    school_id: int,
    camera_id: int,
    req: Optional[TestConnectionRequest] = None,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """Kiểm tra chẩn đoán kết nối tức thì tới camera."""
    _check_scope(school_id, current)
    target_url = None
    if req and req.stream_url and req.stream_url.strip():
        target_url = req.stream_url.strip()
    else:
        cam = CameraService.get_camera_by_id(school_id, camera_id)
        if not cam:
            raise HTTPException(404, "Không tìm thấy camera.")
        if cam["stream_type"] == "WEBCAM":
            return {
                "status": "success",
                "message": "Webcam cắm cổng USB cục bộ, hoạt động trực tiếp qua phần cứng máy tính.",
                "is_webcam": True
            }
        target_url = cam["stream_url"]

    try:
        from edge.net_discovery import check_camera_connection
        return check_camera_connection(target_url)
    except Exception as e:
        raise HTTPException(500, f"Lỗi kiểm tra kết nối: {str(e)}")


@router.post("/{camera_id}/auto-fix-ip")
async def auto_fix_camera_ip(
    school_id: int,
    camera_id: int,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """Tự động sửa IP camera khi đổi modem Wi-Fi."""
    _check_scope(school_id, current)
    cam = CameraService.get_camera_by_id(school_id, camera_id)
    if not cam:
        raise HTTPException(404, "Không tìm thấy camera.")
    old_url = cam["stream_url"]
    if cam["stream_type"] != "RTSP" or not str(old_url).startswith("rtsp://"):
        raise HTTPException(400, "Chỉ áp dụng cho Camera luồng RTSP.")

    from edge.net_discovery import discover_cameras, parse_rtsp_url, check_camera_connection
    parsed = parse_rtsp_url(old_url)
    old_ip = parsed["host"]

    curr_test = check_camera_connection(old_url)
    if curr_test.get("status") == "success":
        return {
            "status": "success",
            "message": f"Camera (IP {old_ip}) đang kết nối rất tốt, không cần sửa đổi.",
            "camera": cam,
            "test": curr_test
        }

    discovered = discover_cameras(timeout_per_ip=0.8)
    if not discovered:
        raise HTTPException(404, "Không tìm thấy Camera RTSP nào trong mạng LAN hiện tại.")

    new_ip = discovered[0]["ip"]
    user_part = f"{parsed['user']}:{parsed['password']}@" if parsed["user"] else ""
    port_part = f":{parsed['port']}" if parsed["port"] != 554 else ":554"
    path_part = parsed["path"] if parsed["path"] else "/Streaming/Channels/101"
    new_url = f"rtsp://{user_part}{new_ip}{port_part}{path_part}"

    CameraService.update_camera(school_id, camera_id, {"stream_url": new_url})
    new_test = check_camera_connection(new_url)

    return {
        "status": "success",
        "message": f"Đã tự động đổi IP camera từ {old_ip} sang {new_ip} thành công!",
        "old_ip": old_ip,
        "new_ip": new_ip,
        "new_url": new_url,
        "test": new_test
    }


# ─── 4. Video Streaming, Snapshot & WebSocket Live ───────────────────────────

def _authorize_viewer(token: Optional[str], authorization: str, school_id: int):
    jwt_token = token
    if not jwt_token and authorization.startswith("Bearer "):
        jwt_token = authorization.removeprefix("Bearer ").strip()

    claims = decode_access_token(jwt_token) if jwt_token else None
    if not claims:
        raise HTTPException(401, "Vui lòng đăng nhập để xem camera.")

    role = claims.get("role", "")
    allowed = ("ADMIN", "PLATFORM_ADMIN", "HEADMASTER", "INSPECTOR", "TEACHER")
    if role not in allowed:
        raise HTTPException(403, "Không có quyền xem trực tiếp camera.")
    if role not in ("ADMIN", "PLATFORM_ADMIN") and claims.get("school_id") != school_id:
        raise HTTPException(403, "Không thuộc trường này.")


@router.get("/{camera_id}/live-stream")
async def camera_live_stream(
    school_id: int,
    camera_id: int,
    token: Optional[str] = Query(None),
    authorization: str = Header(default=""),
):
    """Proxy an toàn luồng MJPEG sang giao thức HTTPS của Web."""
    _authorize_viewer(token, authorization, school_id)
    target_port = CameraStreamService.get_camera_target_port(school_id, camera_id)

    is_ready = await CameraStreamService.probe_camera_port(target_port)
    if not is_ready:
        raise HTTPException(
            503,
            f"Trạm camera AI #{camera_id} (Cổng {target_port}) đang khởi động hoặc chưa sẵn sàng."
        )

    return StreamingResponse(
        CameraStreamService.mjpeg_stream_generator(target_port),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "Expires": "0",
            "X-Accel-Buffering": "no",
            "Access-Control-Allow-Origin": "*",
        }
    )


@router.get("/{camera_id}/snapshot")
async def camera_snapshot(
    school_id: int,
    camera_id: int,
    token: Optional[str] = Query(None),
    authorization: str = Header(default=""),
):
    """Xuất 1 frame ảnh JPEG snapshot tức thời từ camera."""
    _authorize_viewer(token, authorization, school_id)
    target_port = CameraStreamService.get_camera_target_port(school_id, camera_id)
    img_bytes = await CameraStreamService.fetch_camera_snapshot(target_port)
    return Response(
        content=img_bytes,
        media_type="image/jpeg",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate, max-age=0",
            "Access-Control-Allow-Origin": "*",
        }
    )


@router.websocket("/{camera_id}/live-ws")
async def camera_live_ws(
    websocket: WebSocket,
    school_id: int,
    camera_id: int
):
    """Truyền phát video qua WebSocket cho thiết bị mạng yếu."""
    await CameraStreamService.proxy_camera_websocket(websocket, school_id, camera_id)
