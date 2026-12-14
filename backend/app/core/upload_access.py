"""
backend/app/core/upload_access.py — Kiểm soát quyền xem file trong /uploads (Default-Deny).

Ảnh khuôn mặt, ảnh bằng chứng điểm danh, giấy tờ tùy thân (CCCD) và báo cáo chuyên cần là
dữ liệu cá nhân / sinh trắc học nhạy cảm (Nghị định 13/2023/NĐ-CP) nên áp dụng nguyên tắc
MẶC ĐỊNH TỪ CHỐI (Default-Deny):

- default_avatar.png             : công khai.
- avatars/                       : mọi tài khoản đã đăng nhập.
- faces/, proofs/, test_proofs/  : cán bộ trường (GV, Giám thị, BGH, Admin) CÙNG TRƯỜNG,
                                   trạm camera Edge có secret_key hợp lệ CÙNG TRƯỜNG,
                                   học sinh chỉ xem ảnh của chính mình,
                                   phụ huynh chỉ xem ảnh của con đã liên kết.
- idcard_*                       : chủ sở hữu giấy tờ, cán bộ cùng trường, hoặc Super Admin.
- reports/*                      : cán bộ trường (cùng trường với báo cáo) hoặc Super Admin.
- Mọi tệp/thư mục khác           : chỉ Super Admin (mặc định chặn 401/403).
- Tệp thực thi / script (.html, .svg, .js, .py, .sh, .php...) : chặn tuyệt đối (403).
"""
import logging
import os
import re
from typing import Optional

from fastapi import HTTPException, Request

from app.core.security import decode_access_token, constant_time_equals
from app.core.deps import is_token_blacklisted
from app.database import get_db

log = logging.getLogger("upload_access")

STAFF_ROLES = {"TEACHER", "INSPECTOR", "HEADMASTER", "VICE_PRINCIPAL", "ADMIN", "PLATFORM_ADMIN"}
SUPER_ROLES = {"ADMIN", "PLATFORM_ADMIN"}

PUBLIC_FILES = {"default_avatar.png"}
SENSITIVE_PREFIXES = ("faces/", "proofs/", "test_proofs/")
LOGIN_PREFIXES = ("avatars/",)

# Chặn tuyệt đối phục vụ các định dạng có thể chứa mã độc thực thi trên trình duyệt / máy chủ
BLOCKED_EXTENSIONS = {
    ".html", ".htm", ".xhtml", ".svg", ".svgz", ".js", ".mjs", ".cjs",
    ".php", ".py", ".pyc", ".sh", ".bash", ".bat", ".cmd", ".ps1", ".exe", ".dll", ".so",
    ".db", ".sqlite", ".sqlite3", ".env", ".key", ".pem",
}

# attendance_{school}_{studentId}_... / violation_{school}_{studentId}_...
_PROOF_RE = re.compile(r"^(?:attendance|violation)_(\d+)_(\d+)_")
# stranger_{school}_... / occlusion_{school}_...
_PROOF_SCHOOL_RE = re.compile(r"^[a-z]+_(\d+)_")
# reports/attendance_{school}_... or reports/vnEdu_SMAS_{school}_...
_REPORT_SCHOOL_RE = re.compile(r"^(?:attendance|vnedu_smas)_(\d+)_", re.IGNORECASE)
# idcard_{user_id}_{timestamp}.ext
_IDCARD_USER_RE = re.compile(r"^idcard_(\d+)_")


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


def _resolve_schools_for_student_code(clean_code: str) -> set[int]:
    """Tra cứu tập school_id sở hữu mã học sinh khi đường dẫn ảnh dạng phẳng faces/{code}.jpg."""
    if not clean_code:
        return set()
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT school_id, student_code FROM students WHERE is_deleted=0 AND student_code IS NOT NULL"
        ).fetchall()
        matched: set[int] = set()
        for r in rows:
            norm_code = re.sub(r"[^a-zA-Z0-9_-]", "", r["student_code"] or "")
            if norm_code == clean_code and r["school_id"] is not None:
                matched.add(int(r["school_id"]))
        return matched
    except Exception:
        return set()
    finally:
        conn.close()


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
    """Raise HTTPException nếu người gọi không được phép truy cập /uploads/{norm_rel}."""
    ext = os.path.splitext(norm_rel)[1].lower()
    if ext in BLOCKED_EXTENSIONS:
        log.warning(f"[SECURITY_AUDIT] Blocked active/dangerous upload extension request: {norm_rel}")
        raise HTTPException(403, "Định dạng tệp bị chặn vì lý do an ninh.")

    if norm_rel in PUBLIC_FILES:
        return

    is_sensitive = norm_rel.startswith(SENSITIVE_PREFIXES)
    needs_login = norm_rel.startswith(LOGIN_PREFIXES)
    fname = norm_rel.rsplit("/", 1)[-1]
    is_idcard = norm_rel.startswith("idcard_") or "/idcard_" in norm_rel
    is_report = norm_rel.startswith("reports/")

    # 1. Ảnh sinh trắc học / bằng chứng điểm danh
    if is_sensitive:
        file_school, file_code, file_sid = _file_school_and_owner(norm_rel)
        owner_schools: set[int] = {file_school} if file_school is not None else _resolve_schools_for_student_code(file_code or "")

        # 1a. Trạm camera Edge: chỉ xem ảnh khuôn mặt thuộc đúng trường của trạm
        if norm_rel.startswith("faces/"):
            cam_school = _camera_school(request)
            if cam_school is not None:
                if not owner_schools or cam_school in owner_schools:
                    return
                raise HTTPException(403, "Trạm camera không thuộc trường sở hữu ảnh này.")

        claims = get_request_claims(request)
        if not claims:
            raise HTTPException(401, "Yêu cầu đăng nhập để xem ảnh này.")

        role = claims.get("role", "")
        if role in SUPER_ROLES:
            return
        if role in STAFF_ROLES:
            user_school = claims.get("school_id")
            if (file_school is not None and file_school == user_school) or (
                file_school is None and (not owner_schools or user_school in owner_schools)
            ):
                return
            raise HTTPException(403, "Ảnh này thuộc trường khác.")

        # 1b. Học sinh / phụ huynh: chỉ ảnh của chính mình / con mình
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

    # Tất cả các loại tệp còn lại đều bắt buộc đăng nhập
    claims = get_request_claims(request)
    if not claims:
        raise HTTPException(401, "Yêu cầu đăng nhập để xem tài liệu bảo mật.")

    role = claims.get("role", "")
    uid = str(claims.get("user_id") or claims.get("sub") or "")

    # 2. Ảnh đại diện chung (avatars/)
    if needs_login:
        return

    # 3. Giấy tờ tùy thân (CCCD / Thẻ học sinh: idcard_*)
    if is_idcard:
        if role in SUPER_ROLES:
            return
        if fname.startswith(f"idcard_{uid}_"):
            return
        if role in STAFF_ROLES:
            m_owner = _IDCARD_USER_RE.match(fname)
            if m_owner:
                owner_uid = int(m_owner.group(1))
                conn = get_db()
                try:
                    u_row = conn.execute("SELECT school_id FROM users WHERE id=?", (owner_uid,)).fetchone()
                finally:
                    conn.close()
                if u_row and u_row["school_id"] != claims.get("school_id"):
                    log.warning(f"[SECURITY_AUDIT] Cross-school ID card access blocked: staff #{uid} -> {fname}")
                    raise HTTPException(403, "Giấy tờ tùy thân này thuộc trường khác.")
            return
        log.warning(f"[SECURITY_AUDIT] Unauthorized ID card access attempt by user {uid} on {fname}")
        raise HTTPException(403, "Không có quyền xem giấy tờ tùy thân này.")

    # 4. Báo cáo chuyên cần xuất CSV (reports/*) — chỉ cán bộ cùng trường hoặc Super Admin
    if is_report:
        if role in SUPER_ROLES:
            return
        if role not in STAFF_ROLES:
            log.warning(f"[SECURITY_AUDIT] Non-staff user #{uid} ({role}) blocked from report {norm_rel}")
            raise HTTPException(403, "Chỉ cán bộ nhà trường mới có quyền tải báo cáo chuyên cần.")
        m_rep = _REPORT_SCHOOL_RE.match(fname)
        if m_rep and int(m_rep.group(1)) != claims.get("school_id"):
            log.warning(f"[SECURITY_AUDIT] Cross-school report access blocked: staff #{uid} -> {norm_rel}")
            raise HTTPException(403, "Báo cáo này thuộc trường khác.")
        return

    # 5. Mặc định từ chối (Default-Deny) cho mọi đường dẫn chưa phân loại khác trong /uploads
    if role in SUPER_ROLES:
        return
    log.warning(f"[SECURITY_AUDIT] Default-deny blocked access to unclassified upload {norm_rel} by user #{uid}")
    raise HTTPException(403, "Tài liệu không được phép truy cập trực tiếp.")
