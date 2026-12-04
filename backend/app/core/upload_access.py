"""
backend/app/core/upload_access.py — Kiểm soát quyền xem file trong /uploads.

Ảnh khuôn mặt, ảnh bằng chứng điểm danh và ảnh đại diện là dữ liệu cá nhân / sinh trắc
học của học sinh (Nghị định 13/2023/NĐ-CP) nên KHÔNG được phục vụ công khai:

- faces/, proofs/, test_proofs/  : cán bộ trường (GV, Giám thị, BGH, Admin) cùng trường,
                                   trạm camera Edge có secret_key hợp lệ,
                                   học sinh chỉ xem ảnh của chính mình,
                                   phụ huynh chỉ xem ảnh của con đã liên kết.
- avatars/                       : mọi tài khoản đã đăng nhập.
- default_avatar.png             : công khai.

Trình duyệt gửi token qua cookie HttpOnly `access_token` (được đặt tự động ở middleware
khi có header Authorization hợp lệ) nên thẻ <img src="/uploads/..."> vẫn hiển thị bình thường.
"""
import logging
import re
from typing import Optional

from fastapi import HTTPException, Request

from app.core.security import decode_access_token, constant_time_equals
from app.core.deps import is_token_blacklisted
from app.database import get_db

log = logging.getLogger("upload_access")

STAFF_ROLES = {"TEACHER", "INSPECTOR", "HEADMASTER", "ADMIN", "PLATFORM_ADMIN"}
SUPER_ROLES = {"ADMIN", "PLATFORM_ADMIN"}

PUBLIC_FILES = {"default_avatar.png"}
SENSITIVE_PREFIXES = ("faces/", "proofs/", "test_proofs/")
LOGIN_PREFIXES = ("avatars/",)

# attendance_{school}_{studentId}_... / violation_{school}_{studentId}_...
_PROOF_RE = re.compile(r"^(?:attendance|violation)_(\d+)_(\d+)_")
# stranger_{school}_... / occlusion_{school}_...
_PROOF_SCHOOL_RE = re.compile(r"^[a-z]+_(\d+)_")


def get_request_claims(request: Request) -> Optional[dict]:
    """Đọc JWT từ header Authorization hoặc cookie access_token. Trả None nếu không hợp lệ."""
    token = None
    auth_header = request.headers.get("authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header.removeprefix("Bearer ").strip()
    if not token:
        token = request.cookies.get("access_token")
    if not token:
        return None
    claims = decode_access_token(token)
    if not claims or is_token_blacklisted(claims.get("jti")):
        return None
    return claims


def _camera_school(request: Request) -> Optional[int]:
    """Trạm camera Edge xác thực bằng ?school_id=&camera_id=&secret_key=. Trả school_id nếu hợp lệ."""
    qp = request.query_params
    secret = qp.get("secret_key")
    try:
        school_id = int(qp.get("school_id", ""))
        camera_id = int(qp.get("camera_id", ""))
    except ValueError:
        return None
    if not secret:
        return None
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT secret_key FROM camera_stations WHERE id=? AND school_id=?",
            (camera_id, school_id),
        ).fetchone()
    except Exception:
        row = None
    finally:
        conn.close()
    if row and row["secret_key"] and constant_time_equals(row["secret_key"], secret):
        return school_id
    return None


def _file_school_and_owner(norm_rel: str) -> tuple[Optional[int], Optional[str], Optional[int]]:
    """
    Suy ra (school_id, student_code, student_id) mà file thuộc về, nếu đọc được từ đường dẫn.
      faces/{school}/{code}/sample_x.jpg  -> (school, code, None)
      faces/{code}.jpg | faces/{code}_left.jpg -> (None, code, None)
      proofs/attendance_{school}_{sid}_... -> (school, None, sid)
    """
    parts = norm_rel.split("/")
    if parts[0] == "faces":
        if len(parts) >= 4 and parts[1].isdigit():
            return int(parts[1]), parts[2], None
        if len(parts) == 2:
            stem = parts[1].rsplit(".", 1)[0]
            for suf in ("_left", "_right", "_tilt_up", "_tilt_down", "_tilt"):
                if stem.endswith(suf):
                    stem = stem[: -len(suf)]
                    break
            return None, stem, None
        return None, None, None
    if parts[0] in ("proofs", "test_proofs") and len(parts) == 2:
        m = _PROOF_RE.match(parts[1])
        if m:
            return int(m.group(1)), None, int(m.group(2))
        m = _PROOF_SCHOOL_RE.match(parts[1])
        if m:
            return int(m.group(1)), None, None
    return None, None, None


def _student_rows_for_user(conn, claims: dict) -> list:
    """Hồ sơ học sinh mà tài khoản được phép xem: chính mình (STUDENT) hoặc con đã liên kết (PARENT)."""
    uid = claims.get("user_id") or claims.get("sub")
    role = claims.get("role")
    if role == "STUDENT":
        return conn.execute(
            "SELECT id, school_id, student_code FROM students WHERE user_id=? AND is_deleted=0",
            (uid,),
        ).fetchall()
    if role == "PARENT":
        return conn.execute(
            """SELECT s.id, s.school_id, s.student_code FROM parent_student_links psl
               JOIN students s ON s.id = psl.student_id
               WHERE psl.parent_user_id=? AND s.is_deleted=0""",
            (uid,),
        ).fetchall()
    return []


def authorize_upload(norm_rel: str, request: Request) -> None:
    """Raise HTTPException nếu người gọi không được xem file /uploads/{norm_rel}."""
    if norm_rel in PUBLIC_FILES:
        return

    is_sensitive = norm_rel.startswith(SENSITIVE_PREFIXES)
    needs_login = norm_rel.startswith(LOGIN_PREFIXES)
    if not is_sensitive and not needs_login:
        return  # các thư mục khác giữ nguyên hành vi cũ (idcard_/reports/ xử lý riêng)

    file_school, file_code, file_sid = _file_school_and_owner(norm_rel)

    # 1. Trạm camera Edge: chỉ ảnh khuôn mặt của đúng trường
    if is_sensitive and norm_rel.startswith("faces/"):
        cam_school = _camera_school(request)
        if cam_school is not None and (file_school is None or file_school == cam_school):
            return

    claims = get_request_claims(request)
    if not claims:
        raise HTTPException(401, "Yêu cầu đăng nhập để xem ảnh này.")
    if needs_login:
        return

    role = claims.get("role", "")
    if role in SUPER_ROLES:
        return
    if role in STAFF_ROLES:
        if file_school is None or file_school == claims.get("school_id"):
            return
        raise HTTPException(403, "Ảnh này thuộc trường khác.")

    # 2. Học sinh / phụ huynh: chỉ ảnh của chính mình / con mình
    conn = get_db()
    try:
        allowed = _student_rows_for_user(conn, claims)
    finally:
        conn.close()
    for s in allowed:
        if file_code and file_code == re.sub(r"[^a-zA-Z0-9_-]", "", s["student_code"] or ""):
            if file_school is None or file_school == s["school_id"]:
                return
        if file_sid and file_sid == s["id"] and (file_school is None or file_school == s["school_id"]):
            return

    log.warning(f"[SECURITY_AUDIT] User #{claims.get('user_id')} ({role}) bị chặn xem {norm_rel}")
    raise HTTPException(403, "Bạn không có quyền xem ảnh này.")
