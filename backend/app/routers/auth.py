"""
app/routers/auth.py — Authentication & Verified Account endpoints
POST /api/v1/auth/register
POST /api/v1/auth/login
GET  /api/v1/auth/me
POST /api/v1/auth/verify/request-otp
POST /api/v1/auth/verify/submit-otp
POST /api/v1/auth/verify/submit-id-card
GET  /api/v1/auth/verify/pending-list
POST /api/v1/auth/verify/approve
"""
import json, secrets, logging, base64, shutil, re, hashlib
from pathlib import Path
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Depends, Header, Request, Response
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.core.security import (
    generate_salt, hash_password, verify_password,
    create_access_token, decode_access_token,
    create_access_token_with_jti, create_refresh_token,
    constant_time_equals, decode_and_validate_image_b64,
    validate_password_strength,
)
from app.core.deps import get_current_user, get_current_user_optional, require_role
from app.config import (
    APP_DEBUG, JWT_EXPIRE_HOURS,
    OTP_EXPIRE_MINUTES, OTP_LENGTH, OTP_DEV_MODE,
    UPLOAD_DIR, MAX_UPLOAD_MB, EDGE_DATA_DIR,
)
from app.core.rate_limit import (
    check_rate_limit, get_client_ip, is_https_request,
    check_account_lockout, record_auth_failure, clear_auth_failures,
)
from app.core.code_generator import generate_role_code, get_role_prefix

router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])
log    = logging.getLogger("stem.auth")


# ─────────────────────────────────────────────────
# PYDANTIC MODELS
# ─────────────────────────────────────────────────
class RegisterRequest(BaseModel):
    school_id:    Optional[int] = None
    username:     str
    password:     str
    full_name:    str
    role:         str = "STUDENT"    # STUDENT|PARENT|TEACHER|INSPECTOR|HEADMASTER
    phone:        Optional[str] = None
    email:        Optional[str] = None
    dob:          Optional[str] = None
    student_code: Optional[str] = None  # for auto-match
    class_name:   Optional[str] = None
    invite_code:  Optional[str] = None  # for TEACHER/INSPECTOR/HEADMASTER


class LoginRequest(BaseModel):
    school_id:          Optional[int] = None
    username_or_phone:  str
    password:           str


class OtpRequest(BaseModel):
    school_id:  int
    target:     str           # phone number
    otp_type:   str = "PHONE_REGISTER"


class OtpSubmit(BaseModel):
    school_id:  int
    target:     str
    otp_code:   str


class IDCardSubmit(BaseModel):
    school_id:     int
    doc_type:      str = "CCCD"
    doc_data_url:  str   # base64 data URL from frontend
    note:          Optional[str] = None


class ApproveVerification(BaseModel):
    user_id:  int
    status:   str             # VERIFIED | REJECTED
    note:     Optional[str] = None


class ForgotPasswordRequest(BaseModel):
    identity:   str           # username, phone, or email
    school_id:  Optional[int] = None


class ResetPasswordWithOtpRequest(BaseModel):
    identity:      str
    otp_code:      str
    new_password:  str
    school_id:     Optional[int] = None


class AvatarUploadRequest(BaseModel):
    image_b64: str


# ─────────────────────────────────────────────────
# HELPER
# ─────────────────────────────────────────────────
def _user_to_profile(row) -> dict:
    d = dict(row)
    for sensitive in ("password_hash", "salt", "face_embedding_blob"):
        d.pop(sensitive, None)
    return d


def _make_token(user_row: dict) -> str:
    token, _ = create_access_token_with_jti({
        "sub":            str(user_row["id"]),
        "user_id":        user_row["id"],
        "school_id":      user_row["school_id"],
        "username":       user_row["username"],
        "role":           user_row["role"],
        "full_name":      user_row["full_name"],
        "user_code":      user_row.get("user_code") or user_row.get("student_code"),
        "student_code":   user_row.get("student_code"),
        "verified_status": user_row.get("verified_status", "UNVERIFIED"),
    })
    return token


# ─────────────────────────────────────────────────
# REGISTER
# ─────────────────────────────────────────────────
ALLOWED_SELF_REGISTER_ROLES = {"STUDENT", "PARENT", "TEACHER", "INSPECTOR", "HEADMASTER"}


@router.post("/register")
async def register(req: RegisterRequest, request: Request):
    check_rate_limit(f"register:{get_client_ip(request)}", max_calls=10, window_seconds=60)
    try:
        validate_password_strength(req.password or "")
    except ValueError as exc:
        raise HTTPException(422, str(exc))

    conn = get_db()
    try:
        req_role = (req.role or "STUDENT").strip().upper()
        if req_role not in ALLOWED_SELF_REGISTER_ROLES:
            raise HTTPException(403, "Không được phép tự đăng ký vai trò quản trị này.")

        if not req.school_id and req_role not in ("STUDENT", "PARENT"):
            raise HTTPException(403, "Vai trò này bắt buộc phải chọn trường học và có mã mời hợp lệ.")

        # 1. Validate school if provided
        school = None
        if req.school_id:
            school = conn.execute("SELECT * FROM schools WHERE id=? AND status='ACTIVE'", (req.school_id,)).fetchone()
            if not school:
                raise HTTPException(404, "Không tìm thấy trường học hoặc trường đang tạm ngưng.")

            # Parse school form_config and validate required fields
            form_cfg = json.loads(school["form_config"] or "{}")
            role_cfg = form_cfg.get(req_role.lower(), {})

            if role_cfg.get("require_phone") and not req.phone:
                raise HTTPException(422, f"Trường {school['name']} yêu cầu bắt buộc nhập Số Điện Thoại cho vai trò {req_role}.")
            if req_role in ("TEACHER", "INSPECTOR"):
                valid_code = school["teacher_invite_code"] if req_role == "TEACHER" else school["inspector_invite_code"]
                if not valid_code or not req.invite_code or not constant_time_equals(req.invite_code.strip(), str(valid_code).strip()):
                    raise HTTPException(422, "Mã mời không đúng hoặc đã hết hạn. Liên hệ Ban Giám Hiệu.")
            if req_role == "HEADMASTER":
                valid_bgh = school["bgh_invite_code"]
                if not valid_bgh or not req.invite_code or not constant_time_equals(req.invite_code.strip(), str(valid_bgh).strip()):
                    raise HTTPException(422, "Mã mời Ban Giám Hiệu không đúng.")

        # 2. Check duplicate username & phone
        if req.school_id:
            dup = conn.execute(
                "SELECT id FROM users WHERE (school_id=? OR school_id IS NULL) AND (username=? OR (phone=? AND phone IS NOT NULL))",
                (req.school_id, req.username, req.phone)
            ).fetchone()
        else:
            dup = conn.execute(
                "SELECT id FROM users WHERE username=? OR (phone=? AND phone IS NOT NULL)",
                (req.username, req.phone)
            ).fetchone()
        if dup:
            raise HTTPException(409, "Tên đăng nhập hoặc Số điện thoại đã được đăng ký.")

        # 3. Determine verified_status
        verified_status     = "UNVERIFIED"
        verification_method = "SELF_REGISTER" if not school else None
        verification_note   = "Tài khoản người dùng mới (chưa tham gia trường)" if not school else None

        if school:
            if req_role == "STUDENT" and req.student_code:
                hs = conn.execute(
                    "SELECT id FROM students WHERE school_id=? AND student_code=? AND (parent_phone=? OR parent_phone IS NULL)",
                    (req.school_id, req.student_code, req.phone)
                ).fetchone()
                if hs:
                    verified_status     = "VERIFIED"
                    verification_method = "AUTO_MATCH"
                    verification_note   = f"Khớp danh bộ: Mã HS {req.student_code}"

            if req_role == "PARENT" and req.phone:
                hs_linked = conn.execute(
                    "SELECT id FROM students WHERE school_id=? AND parent_phone=?",
                    (req.school_id, req.phone)
                ).fetchone()
                if hs_linked:
                    verified_status     = "VERIFIED"
                    verification_method = "AUTO_MATCH"
                    verification_note   = "SĐT khớp với danh bộ phụ huynh"

            if req_role == "TEACHER" and req.invite_code == school["teacher_invite_code"]:
                verified_status     = "VERIFIED"
                verification_method = "INVITE_CODE"
                verification_note   = "Mã mời GVCN hợp lệ"

            if req_role == "INSPECTOR" and req.invite_code == school["inspector_invite_code"]:
                verified_status     = "VERIFIED"
                verification_method = "INVITE_CODE"
                verification_note   = "Mã mời Giám Thị hợp lệ"

            if req_role == "HEADMASTER" and req.invite_code == school["bgh_invite_code"]:
                verified_status     = "VERIFIED"
                verification_method = "INVITE_CODE"
                verification_note   = "Mã mời Ban Giám Hiệu hợp lệ"

        # 4. Automatically generate unique code for the user based on role
        if req_role == "STUDENT" and req.student_code and req.student_code.strip():
            user_code = req.student_code.strip().upper()
            student_code = user_code
        else:
            user_code = generate_role_code(conn, req.school_id, req_role)
            student_code = user_code if req_role == "STUDENT" else None

        # 5. Create user
        salt = generate_salt()
        pw   = hash_password(req.password, salt)

        conn.execute("""
            INSERT INTO users (
                school_id, username, email, phone, password_hash, salt,
                full_name, dob, role, status,
                verified_status, verification_method, verification_note,
                user_code, student_code, class_name
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            req.school_id, req.username, req.email, req.phone, pw, salt,
            req.full_name, req.dob, req_role, "ACTIVE",
            verified_status, verification_method, verification_note,
            user_code, student_code, req.class_name
        ))
        user_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

        # Phân giải class_id từ class_name nếu có
        class_id = None
        if req.school_id and req.class_name and req.class_name.strip():
            c_row = conn.execute(
                "SELECT id FROM classes WHERE school_id=? AND name=? AND is_active=1",
                (req.school_id, req.class_name.strip())
            ).fetchone()
            if c_row:
                class_id = c_row["id"]

        # If student and school provided, link or create record in students table
        if req.school_id and req_role == "STUDENT":
            existing_stu = conn.execute("SELECT id FROM students WHERE school_id=? AND student_code=?", (req.school_id, student_code)).fetchone()
            if not existing_stu:
                qr_token = f"QR-{student_code}-{secrets.token_hex(4).upper()}"
                conn.execute("""
                    INSERT INTO students (user_id, school_id, class_id, student_code, full_name, dob, parent_phone, qr_token, current_points, is_active)
                    VALUES (?,?,?,?,?,?,?,?,100,1)
                """, (user_id, req.school_id, class_id, student_code, req.full_name, req.dob, req.phone, qr_token))
            else:
                conn.execute("UPDATE students SET user_id=?, class_id=COALESCE(class_id, ?) WHERE id=?", (user_id, class_id, existing_stu["id"]))

        # If parent and school provided, link to matching students in parent_student_links
        elif req.school_id and req_role == "PARENT":
            matched_students = []
            if req.student_code and req.student_code.strip():
                s_by_code = conn.execute("SELECT id FROM students WHERE school_id=? AND student_code=?", (req.school_id, req.student_code.strip())).fetchone()
                if s_by_code:
                    matched_students.append(s_by_code["id"])
            if req.phone:
                s_by_phone = conn.execute("SELECT id FROM students WHERE school_id=? AND parent_phone=?", (req.school_id, req.phone)).fetchall()
                for s in s_by_phone:
                    if s["id"] not in matched_students:
                        matched_students.append(s["id"])

            for sid in matched_students:
                conn.execute("""
                    INSERT OR IGNORE INTO parent_student_links (parent_user_id, student_id, school_id, relation_name, verified_status, verified_at)
                    VALUES (?, ?, ?, 'Phụ huynh', 'VERIFIED', datetime('now','localtime'))
                """, (user_id, sid, req.school_id))

        rt, rt_jti = create_refresh_token(user_id)
        conn.execute("""
            INSERT INTO user_refresh_tokens (user_id, jti, expires_at)
            VALUES (?, ?, datetime('now', '+14 days'))
        """, (user_id, rt_jti))
        conn.commit()

        user_row = dict(conn.execute(
            "SELECT * FROM users WHERE id=?", (user_id,)
        ).fetchone())

        token = _make_token(user_row)
        role_label = {
            "STUDENT": "Học Sinh",
            "TEACHER": "Giáo Viên",
            "PARENT": "Phụ Huynh",
            "INSPECTOR": "Giám Thị",
            "HEADMASTER": "Ban Giám Hiệu",
            "VICE_PRINCIPAL": "Phó Hiệu Trưởng",
            "ADMIN": "Quản Trị Viên"
        }.get(req_role, req_role)

        msg = f"Đăng ký tài khoản {role_label} thành công!"
        if req.school_id:
            msg += f" Mã định danh: {user_code}"
        else:
            msg += " Vui lòng chọn ngôi trường của bạn để bắt đầu tham gia."

        return {
            "status": "success",
            "message": msg,
            "user_code": user_code,
            "student_code": student_code or user_code,
            "access_token": token,
            "refresh_token": rt,
            "user": _user_to_profile(user_row)
        }
    finally:
        conn.close()


# ─────────────────────────────────────────────────
# LOGIN
# ─────────────────────────────────────────────────
@router.post("/login")
async def login(req: LoginRequest, request: Request, response: Response):
    check_rate_limit(f"login:{get_client_ip(request)}", max_calls=5, window_seconds=60)
    acct_key = f"acct_login:{req.username_or_phone.strip().lower()}"
    check_account_lockout(acct_key, max_failures=5, window_seconds=300)
    conn = get_db()
    try:
        username_lower = req.username_or_phone.strip().lower()

        # ── Platform Admin login (tra cứu database, hỗ trợ đồng bộ từ .env) ──
        if username_lower in ("admin", "admin@stemapp.vn"):
            admin = conn.execute(
                "SELECT * FROM platform_admins WHERE (email=? OR email=?) AND is_active=1",
                ("admin@stemapp.vn", req.username_or_phone.strip())
            ).fetchone()

            from app.config import PLATFORM_ADMIN_PASSWORD
            is_valid = False
            if admin and admin["password_hash"] and verify_password(req.password, admin["salt"], admin["password_hash"]):
                is_valid = True
            elif (
                (not admin or not admin["password_hash"])
                and PLATFORM_ADMIN_PASSWORD
                and constant_time_equals(req.password, PLATFORM_ADMIN_PASSWORD)
            ):
                is_valid = True
                new_salt = generate_salt()
                new_hash = hash_password(PLATFORM_ADMIN_PASSWORD, new_salt)
                conn.execute("UPDATE platform_admins SET password_hash=?, salt=? WHERE email='admin@stemapp.vn'", (new_hash, new_salt))
                conn.execute("UPDATE users SET password_hash=?, salt=? WHERE username='admin'", (new_hash, new_salt))
                conn.commit()
                admin = conn.execute("SELECT * FROM platform_admins WHERE email='admin@stemapp.vn'").fetchone()

            if not is_valid:
                fails = record_auth_failure(acct_key, window_seconds=300)
                if fails >= 5:
                    log.warning(f"[SECURITY_AUDIT] Admin login locked out after {fails} failures from {get_client_ip(request)}")
                raise HTTPException(401, "Tài khoản hoặc mật khẩu Quản Trị Viên không đúng.")
            clear_auth_failures(acct_key)

            # Xác định school_id hợp lệ cho tài khoản admin
            target_school_id = req.school_id
            if not target_school_id:
                first_school = conn.execute("SELECT id FROM schools ORDER BY id ASC LIMIT 1").fetchone()
                if first_school:
                    target_school_id = first_school["id"]

            # Tìm kiếm tài khoản admin đã có trong bảng users
            user_row = None
            if req.school_id:
                user_row = conn.execute("SELECT * FROM users WHERE username='admin' AND school_id=?", (req.school_id,)).fetchone()
            if not user_row and target_school_id:
                user_row = conn.execute("SELECT * FROM users WHERE username='admin' AND school_id=?", (target_school_id,)).fetchone()
            if not user_row:
                user_row = conn.execute("SELECT * FROM users WHERE username='admin' ORDER BY id DESC LIMIT 1").fetchone()

            if not user_row:
                cur_u = conn.execute("""
                    INSERT INTO users (school_id, username, password_hash, salt, full_name, role, status)
                    VALUES (?, 'admin', ?, ?, 'Admin User', 'ADMIN', 'ACTIVE')
                """, (target_school_id, admin["password_hash"], admin["salt"]))
                conn.commit()
                admin_user_id = cur_u.lastrowid
                user_school_id = target_school_id
            else:
                admin_user_id = user_row["id"]
                user_school_id = user_row["school_id"] or target_school_id

            admin_user = {
                "id":                  admin_user_id,
                "school_id":           user_school_id,
                "username":            "admin",
                "email":               admin["email"],
                "role":                "ADMIN",
                "full_name":           admin["full_name"],
                "status":              "ACTIVE",
                "verified_status":     "VERIFIED",
                "verification_method": "MASTER_KEY",
                "verification_note":   "Tài khoản Quản Trị Tối Cao — Toàn Quyền Hệ Thống"
            }
            rt, rt_jti = create_refresh_token(admin_user_id)
            conn.execute("""
                INSERT INTO user_refresh_tokens (user_id, jti, expires_at)
                VALUES (?, ?, datetime('now', '+14 days'))
            """, (admin_user_id, rt_jti))
            conn.commit()
            token = _make_token(admin_user)
            response.set_cookie(
                key="access_token",
                value=token,
                max_age=JWT_EXPIRE_HOURS * 3600,
                httponly=True,
                secure=(not APP_DEBUG) or is_https_request(request),
                samesite="lax",
                path="/",
            )
            return {
                "status":        "success",
                "message":       "Đăng nhập thành công với vai trò Quản Trị Viên Toàn Quyền.",
                "access_token":  token,
                "refresh_token": rt,
                "token_type":    "bearer",
                "user":          admin_user
            }

        # ── Tìm tài khoản người dùng theo username / phone / email ──
        candidates = conn.execute("""
            SELECT * FROM users
            WHERE status='ACTIVE' AND (username=? OR phone=? OR email=?)
        """, (req.username_or_phone, req.username_or_phone, req.username_or_phone)).fetchall()

        if not candidates:
            record_auth_failure(acct_key, window_seconds=300)
            raise HTTPException(401, "Tên đăng nhập hoặc Mật khẩu không đúng.")

        # Đối chiếu mật khẩu
        matching = [c for c in candidates if verify_password(req.password, c["salt"], c["password_hash"])]
        if not matching:
            fails = record_auth_failure(acct_key, window_seconds=300)
            if fails >= 5:
                log.warning(f"[SECURITY_AUDIT] Account '{username_lower}' locked out after {fails} failed logins from {get_client_ip(request)}")
            raise HTTPException(401, "Tên đăng nhập hoặc Mật khẩu không đúng.")
        clear_auth_failures(acct_key)

        # Xác định user chính xác (nếu chỉ định trường thì lấy theo trường, ngược lại tự động lấy user)
        if req.school_id is not None:
            user_match = next((c for c in matching if c["school_id"] == req.school_id), None)
            if not user_match:
                raise HTTPException(401, "Tài khoản không thuộc trường học đã chọn.")
        elif len(matching) == 1:
            user_match = matching[0]
        else:
            raise HTTPException(422, "Tài khoản của bạn tồn tại ở nhiều trường. Vui lòng chọn trường học cụ thể.")

        user_row = dict(user_match)

        # Học sinh thuộc trường đăng nhập LẦN ĐẦU phải được GVCN / BGH / Admin duyệt
        if (user_row.get("role") == "STUDENT" and user_row.get("school_id")
                and not user_row.get("login_approved")):
            conn.execute(
                "UPDATE users SET login_requested_at=datetime('now','localtime') WHERE id=?",
                (user_row["id"],),
            )
            conn.commit()
            log.info(f"[AUTH] Học sinh #{user_row['id']} ({user_row.get('username')}) đăng nhập lần đầu — chờ duyệt.")
            raise HTTPException(403, detail={
                "code": "PENDING_LOGIN_APPROVAL",
                "message": "Tài khoản của bạn đang chờ Giáo viên chủ nhiệm hoặc Ban Giám Hiệu duyệt. "
                           "Vui lòng báo thầy cô duyệt rồi đăng nhập lại.",
            })

        conn.execute("UPDATE users SET last_login_at=datetime('now','localtime') WHERE id=?", (user_row["id"],))
        rt, rt_jti = create_refresh_token(user_row["id"])
        conn.execute("""
            INSERT INTO user_refresh_tokens (user_id, jti, expires_at)
            VALUES (?, ?, datetime('now', '+14 days'))
        """, (user_row["id"], rt_jti))
        conn.commit()

        token = _make_token(user_row)
        response.set_cookie(
            key="access_token",
            value=token,
            max_age=JWT_EXPIRE_HOURS * 3600,
            httponly=True,
            secure=(not APP_DEBUG) or is_https_request(request),
            samesite="lax",
            path="/",
        )
        return {
            "status":        "success",
            "message":       "Đăng nhập thành công.",
            "access_token":  token,
            "refresh_token": rt,
            "token_type":    "bearer",
            "user":          _user_to_profile(user_row)
        }
    finally:
        conn.close()


# ─────────────────────────────────────────────────
# QR LOGIN — quét mã QR in sẵn để vào thẳng tài khoản (Ban giám khảo / trình diễn)
# ─────────────────────────────────────────────────
class QrLoginRequest(BaseModel):
    code: str
    device_id: Optional[str] = None  # mã ngẫu nhiên lưu trên điện thoại, để nhận lại đúng suất


def hash_quick_login_code(code: str) -> str:
    return hashlib.sha256(code.strip().encode("utf-8")).hexdigest()


def _claim_pool_slot(conn, link_id: int, device_id: Optional[str]):
    """
    Mã QR chung có nhiều suất: trả về user_id của suất dành cho thiết bị này.
      1. Thiết bị đã nhận suất trước đó  → trả lại đúng suất đó.
      2. Còn suất trống                    → nhận suất trống có số nhỏ nhất.
      3. Hết suất trống                    → lấy lại suất đã nhận lâu nhất mà CHƯA quét mặt.
    Trả về None nếu mã không dùng suất; ném 409 nếu mọi suất đều đã có khuôn mặt.
    """
    if not conn.execute("SELECT 1 FROM quick_login_pool WHERE link_id=? LIMIT 1", (link_id,)).fetchone():
        return None
    dev = hash_quick_login_code(device_id) if device_id and 16 <= len(device_id.strip()) <= 128 else None
    if dev:
        mine = conn.execute("SELECT user_id FROM quick_login_pool WHERE link_id=? AND device_hash=?", (link_id, dev)).fetchone()
        if mine:
            return mine["user_id"]
    for _ in range(5):  # chống 2 điện thoại cùng giành một suất
        free = conn.execute("""
            SELECT p.id, p.user_id, p.device_hash FROM quick_login_pool p
            LEFT JOIN students s ON s.user_id = p.user_id AND s.is_deleted = 0
            WHERE p.link_id = ? AND (p.device_hash IS NULL OR s.face_photo_url IS NULL OR s.face_photo_url = '')
            ORDER BY (p.device_hash IS NOT NULL), p.claimed_at, p.slot LIMIT 1
        """, (link_id,)).fetchone()
        if not free:
            raise HTTPException(409, detail={
                "code": "QR_POOL_FULL",
                "message": "Tất cả các suất của mã QR này đã được sử dụng. Vui lòng liên hệ Ban tổ chức.",
            })
        cur = conn.execute("""
            UPDATE quick_login_pool SET device_hash=?, claimed_at=datetime('now','localtime')
            WHERE id=? AND device_hash IS ?
        """, (dev, free["id"], free["device_hash"]))
        if cur.rowcount == 1:
            return free["user_id"]
    raise HTTPException(503, "Hệ thống đang bận, vui lòng quét lại.")


@router.post("/qr-login")
async def qr_login(req: QrLoginRequest, request: Request, response: Response):
    check_rate_limit(f"qr_login:{get_client_ip(request)}", max_calls=10, window_seconds=60)
    code = (req.code or "").strip()
    if not (20 <= len(code) <= 128):
        raise HTTPException(401, "Mã QR không hợp lệ hoặc đã hết hạn.")
    conn = get_db()
    try:
        row = conn.execute("""
            SELECT q.id AS link_id, u.*
            FROM quick_login_links q JOIN users u ON u.id = q.user_id
            WHERE q.code_hash = ? AND q.revoked_at IS NULL
              AND q.expires_at > datetime('now','localtime') AND u.status = 'ACTIVE'
        """, (hash_quick_login_code(code),)).fetchone()
        if not row:
            log.warning(f"[SECURITY_AUDIT] QR login thất bại từ {get_client_ip(request)}")
            raise HTTPException(401, "Mã QR không hợp lệ hoặc đã hết hạn.")
        user_row = dict(row)
        link_id = user_row.pop("link_id")
        slot_uid = _claim_pool_slot(conn, link_id, req.device_id)
        if slot_uid is not None and slot_uid != user_row["id"]:
            slot_row = conn.execute("SELECT * FROM users WHERE id=? AND status='ACTIVE'", (slot_uid,)).fetchone()
            if not slot_row:
                raise HTTPException(401, "Mã QR không hợp lệ hoặc đã hết hạn.")
            user_row = dict(slot_row)
        if user_row.get("role") not in ("STUDENT", "PARENT"):
            # Không cho QR mở tài khoản có quyền quản trị
            raise HTTPException(403, "Mã QR này không được phép dùng cho tài khoản quản trị.")
        if user_row.get("role") == "STUDENT" and user_row.get("school_id") and not user_row.get("login_approved"):
            raise HTTPException(403, detail={
                "code": "PENDING_LOGIN_APPROVAL",
                "message": "Tài khoản của mã QR này chưa được duyệt đăng nhập.",
            })

        conn.execute("UPDATE quick_login_links SET use_count = use_count + 1, last_used_at = datetime('now','localtime') WHERE id=?", (link_id,))
        conn.execute("UPDATE users SET last_login_at=datetime('now','localtime') WHERE id=?", (user_row["id"],))
        rt, rt_jti = create_refresh_token(user_row["id"])
        conn.execute("""
            INSERT INTO user_refresh_tokens (user_id, jti, expires_at, device_info)
            VALUES (?, ?, datetime('now', '+14 days'), 'QR_LOGIN')
        """, (user_row["id"], rt_jti))
        conn.commit()
        log.info(f"[AUTH] QR login: user #{user_row['id']} ({user_row.get('username')}) từ {get_client_ip(request)}")

        token = _make_token(user_row)
        response.set_cookie(
            key="access_token", value=token, max_age=JWT_EXPIRE_HOURS * 3600,
            httponly=True, secure=(not APP_DEBUG) or is_https_request(request), samesite="lax", path="/",
        )
        return {
            "status": "success",
            "message": "Đăng nhập bằng mã QR thành công.",
            "access_token": token,
            "refresh_token": rt,
            "token_type": "bearer",
            "user": _user_to_profile(user_row),
        }
    finally:
        conn.close()


# ─────────────────────────────────────────────────
# ME  (profile of current user)
# ─────────────────────────────────────────────────
@router.get("/me")
async def me(current: dict = Depends(get_current_user)):
    # Master Admin profile
    if current.get("role") in ("ADMIN", "PLATFORM_ADMIN"):
        sch_id = current.get("school_id")
        admin_email = current.get("email", "admin@stemapp.vn")
        admin_phone = None
        admin_name = current.get("full_name", "👑 Quản Trị Viên Hệ Thống (Master Admin)")
        conn = get_db()
        try:
            if not sch_id:
                first_sch = conn.execute("SELECT id FROM schools ORDER BY id ASC LIMIT 1").fetchone()
                sch_id = first_sch["id"] if first_sch else None
            adm = conn.execute(
                "SELECT id, email, phone, full_name FROM platform_admins WHERE id=? OR email=? LIMIT 1",
                (current.get("user_id"), admin_email),
            ).fetchone()
            if adm:
                admin_email = adm["email"] or admin_email
                admin_phone = adm["phone"]
                admin_name = adm["full_name"] or admin_name
        finally:
            conn.close()
        return {
            "status": "success",
            "user": {
                "id": current.get("user_id", 999999),
                "school_id": sch_id,
                "username": current.get("username", "admin"),
                "email": admin_email,
                "phone": admin_phone,
                "role": "ADMIN",
                "full_name": admin_name,
                "verified_status": "VERIFIED",
                "verification_method": "MASTER_KEY",
                "verification_note": "Tài khoản Quản Trị Tối Cao — Toàn Quyền Hệ Thống"
            }
        }

    conn = get_db()
    try:
        if current.get("school_id"):
            row = conn.execute(
                "SELECT * FROM users WHERE id=? AND school_id=?",
                (current["user_id"], current["school_id"])
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM users WHERE id=?",
                (current["user_id"],)
            ).fetchone()
        if not row:
            raise HTTPException(404, "Không tìm thấy tài khoản.")
        user_dict = _user_to_profile(dict(row))
        user_school_id = user_dict.get("school_id")

        if user_school_id:
            if user_dict.get("role") == "PARENT":
                children_rows = conn.execute("""
                    SELECT s.id, s.student_code, s.full_name, s.current_points, s.qr_token, c.name as class_name
                    FROM students s
                    LEFT JOIN classes c ON s.class_id = c.id
                    WHERE s.id IN (SELECT student_id FROM parent_student_links WHERE parent_user_id=?)
                       OR (s.parent_phone IS NOT NULL AND s.parent_phone=? AND s.school_id=?)
                """, (current["user_id"], user_dict.get("phone"), user_school_id)).fetchall()
                user_dict["children"] = [dict(ch) for ch in children_rows]
            elif user_dict.get("role") == "STUDENT":
                stu_row = conn.execute("""
                    SELECT s.id, s.class_id, s.student_code, s.full_name, s.current_points, s.qr_token, s.face_approved, s.face_photo_url, c.name as class_name,
                           COALESCE((SELECT COUNT(*) FROM student_face_samples sfs WHERE sfs.student_id=s.id AND sfs.school_id=s.school_id), 0) as face_samples_count
                    FROM students s
                    LEFT JOIN classes c ON s.class_id = c.id
                    WHERE s.user_id=? AND s.school_id=?
                """, (current["user_id"], user_school_id)).fetchone()
                if not stu_row and user_dict.get("student_code"):
                    stu_row = conn.execute("""
                        SELECT s.id, s.class_id, s.student_code, s.full_name, s.current_points, s.qr_token, s.face_approved, s.face_photo_url, c.name as class_name,
                               COALESCE((SELECT COUNT(*) FROM student_face_samples sfs WHERE sfs.student_id=s.id AND sfs.school_id=s.school_id), 0) as face_samples_count
                        FROM students s
                        LEFT JOIN classes c ON s.class_id = c.id
                        WHERE s.student_code=? AND s.school_id=?
                    """, (user_dict["student_code"], user_school_id)).fetchone()
                if stu_row:
                    stu_data = dict(stu_row)
                    user_dict["student_profile"] = stu_data
                    user_dict["face_samples_count"] = stu_data.get("face_samples_count", 0)
                    user_dict["face_photo_url"] = stu_data.get("face_photo_url")
                    if not user_dict.get("avatar_url") and stu_data.get("face_photo_url"):
                        user_dict["avatar_url"] = stu_data.get("face_photo_url")
            elif user_dict.get("role") == "TEACHER":
                hr_class = conn.execute("""
                    SELECT id, name, grade_level FROM classes
                    WHERE school_id=? AND homeroom_teacher_id=? AND is_active=1
                    LIMIT 1
                """, (user_school_id, current["user_id"])).fetchone()
                if hr_class:
                    user_dict["is_homeroom_teacher"] = True
                    user_dict["homeroom_class_id"] = hr_class["id"]
                    user_dict["homeroom_class_name"] = hr_class["name"]
                    user_dict["class_name"] = hr_class["name"]
                else:
                    user_dict["is_homeroom_teacher"] = False
                    user_dict["homeroom_class_id"] = None
                    user_dict["homeroom_class_name"] = None
                    user_dict["class_name"] = None

        return {"status": "success", "user": user_dict}
    finally:
        conn.close()


class UpdateMyProfileRequest(BaseModel):
    phone: Optional[str] = None
    email: Optional[str] = None
    full_name: Optional[str] = None


def _normalize_phone_input(raw: Optional[str]) -> Optional[str]:
    if raw is None:
        return None
    cleaned = re.sub(r"[\s\-.()]+", "", raw.strip())
    if not cleaned:
        return ""
    if cleaned.startswith("+84"):
        cleaned = "0" + cleaned[3:]
    elif cleaned.startswith("84") and len(cleaned) >= 11:
        cleaned = "0" + cleaned[2:]
    if not re.match(r"^0\d{8,10}$", cleaned):
        raise HTTPException(422, "Số điện thoại không hợp lệ (ví dụ: 0912345678).")
    return cleaned


def _normalize_email_input(raw: Optional[str]) -> Optional[str]:
    if raw is None:
        return None
    cleaned = raw.strip().lower()
    if not cleaned:
        return ""
    if len(cleaned) > 120 or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", cleaned):
        raise HTTPException(422, "Địa chỉ email/Gmail không hợp lệ.")
    return cleaned


@router.put("/me")
async def update_my_profile(req: UpdateMyProfileRequest, current: dict = Depends(get_current_user)):
    """Người dùng tự cập nhật thông tin cá nhân (SĐT, Gmail/Email, Họ tên) của chính mình."""
    phone_val = _normalize_phone_input(req.phone)
    email_val = _normalize_email_input(req.email)
    name_val: Optional[str] = None
    if req.full_name is not None:
        trimmed_name = req.full_name.strip()
        if trimmed_name:
            if len(trimmed_name) < 2 or len(trimmed_name) > 120:
                raise HTTPException(422, "Họ và tên phải từ 2 đến 120 ký tự.")
            name_val = trimmed_name

    conn = get_db()
    try:
        user_id = current.get("user_id") or current.get("sub")
        role = current.get("role")

        if role in ("ADMIN", "PLATFORM_ADMIN"):
            adm = conn.execute(
                "SELECT * FROM platform_admins WHERE id=? OR email=? LIMIT 1",
                (user_id, current.get("email", "admin@stemapp.vn")),
            ).fetchone()
            if not adm:
                raise HTTPException(404, "Không tìm thấy tài khoản quản trị viên.")

            updates, params = [], []
            if email_val is not None:
                if not email_val:
                    raise HTTPException(422, "Tài khoản Quản trị viên không được để trống Email.")
                dup = conn.execute(
                    "SELECT id FROM platform_admins WHERE LOWER(email)=? AND id!=?",
                    (email_val, adm["id"]),
                ).fetchone()
                if dup:
                    raise HTTPException(409, "Email này đã được tài khoản quản trị khác sử dụng.")
                updates.append("email=?")
                params.append(email_val)
            if phone_val is not None:
                updates.append("phone=?")
                params.append(phone_val or None)
            if name_val is not None:
                updates.append("full_name=?")
                params.append(name_val)

            if updates:
                params.append(adm["id"])
                conn.execute(f"UPDATE platform_admins SET {', '.join(updates)} WHERE id=?", tuple(params))
                conn.commit()

            updated = conn.execute(
                "SELECT id, email, phone, full_name FROM platform_admins WHERE id=?",
                (adm["id"],),
            ).fetchone()
            return {
                "status": "success",
                "message": "Cập nhật thông tin cá nhân thành công.",
                "user": {
                    "id": updated["id"],
                    "school_id": current.get("school_id"),
                    "username": current.get("username", "admin"),
                    "email": updated["email"],
                    "phone": updated["phone"],
                    "role": "ADMIN",
                    "full_name": updated["full_name"],
                    "verified_status": "VERIFIED",
                },
            }

        row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Không tìm thấy tài khoản.")

        updates, params = [], []
        if phone_val is not None:
            new_phone = phone_val or None
            if new_phone:
                if row["school_id"] is not None:
                    dup = conn.execute(
                        "SELECT id FROM users WHERE school_id=? AND phone=? AND id!=?",
                        (row["school_id"], new_phone, row["id"]),
                    ).fetchone()
                else:
                    dup = conn.execute(
                        "SELECT id FROM users WHERE school_id IS NULL AND phone=? AND id!=?",
                        (new_phone, row["id"]),
                    ).fetchone()
                if dup:
                    raise HTTPException(409, "Số điện thoại này đã được tài khoản khác trong trường sử dụng.")
            updates.append("phone=?")
            params.append(new_phone)

        if email_val is not None:
            updates.append("email=?")
            params.append(email_val or None)

        if name_val is not None:
            updates.append("full_name=?")
            params.append(name_val)

        if updates:
            updates.append("updated_at=datetime('now','localtime')")
            params.append(row["id"])
            conn.execute(f"UPDATE users SET {', '.join(updates)} WHERE id=?", tuple(params))
            conn.commit()

        updated_row = conn.execute("SELECT * FROM users WHERE id=?", (row["id"],)).fetchone()
        log.info(f"[AUTH] User #{row['id']} ({row['username']}) tự cập nhật thông tin cá nhân.")
        return {
            "status": "success",
            "message": "Cập nhật thông tin cá nhân thành công.",
            "user": _user_to_profile(dict(updated_row)),
        }
    finally:
        conn.close()


@router.post("/me/avatar")
async def update_my_avatar(req: AvatarUploadRequest, current: dict = Depends(get_current_user)):
    """
    Cập nhật ảnh đại diện cá nhân cho bất kỳ tài khoản nào (Admin, Giáo viên, Học sinh, Phụ huynh).
    Nếu là tài khoản học sinh, tự động đồng bộ ảnh vào hệ thống nhận diện FaceID và máy camera Edge.
    """
    if not req.image_b64:
        raise HTTPException(422, "Thiếu dữ liệu ảnh đại diện.")

    try:
        data, _ext = decode_and_validate_image_b64(req.image_b64, max_mb=MAX_UPLOAD_MB)
    except ValueError as exc:
        msg = str(exc)
        raise HTTPException(413 if "kích thước cho phép" in msg else 422, msg)

    uid = current.get("user_id") or current.get("id")
    sch_id = current.get("school_id") or 10
    role = current.get("role")

    # 1. Lưu ảnh đã xóa sạch EXIF GPS vào uploads/avatars/user_{uid}.jpg với quyền 0600
    from app.core.crypto import write_private_file
    avatar_dir = UPLOAD_DIR / "avatars"
    avatar_path = avatar_dir / f"user_{uid}.jpg"
    write_private_file(avatar_path, data, encrypt=False)

    avatar_rel_url = f"/uploads/avatars/user_{uid}.jpg"

    conn = get_db()
    try:
        # Cập nhật avatar_url trong bảng users
        conn.execute("UPDATE users SET avatar_url=?, updated_at=datetime('now','localtime') WHERE id=?", (avatar_rel_url, uid))

        # 2. Nếu là học sinh, cập nhật luôn sang bảng students và camera edge
        stu = None
        if role == "STUDENT":
            stu = conn.execute("SELECT * FROM students WHERE user_id=? OR (student_code=? AND school_id=?)", (uid, current.get("student_code"), sch_id)).fetchone()
        elif current.get("student_code"):
            stu = conn.execute("SELECT * FROM students WHERE student_code=? AND school_id=?", (current.get("student_code"), sch_id)).fetchone()

        if stu:
            s_code = re.sub(r"[^a-zA-Z0-9_-]", "", stu["student_code"])
            # Lưu bản sao vào uploads/faces/{student_code}.jpg
            face_dir = UPLOAD_DIR / "faces"
            face_dir.mkdir(parents=True, exist_ok=True)
            face_path = face_dir / f"{s_code}.jpg"
            shutil.copy2(str(avatar_path), str(face_path))

            # Lưu vào sample_0_center
            sample_dir = face_dir / str(sch_id) / s_code
            sample_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(str(avatar_path), str(sample_dir / "sample_0_center.jpg"))

            # Cập nhật bảng students
            conn.execute(
                "UPDATE students SET face_photo_url=?, face_approved='APPROVED', updated_at=datetime('now','localtime') WHERE id=?",
                (avatar_rel_url, stu["id"])
            )

            # Cập nhật bảng student_face_samples (CENTER)
            conn.execute("DELETE FROM student_face_samples WHERE student_id=? AND school_id=? AND sample_index=0", (stu["id"], sch_id))
            conn.execute("""
                INSERT INTO student_face_samples (student_id, school_id, sample_index, angle_type, yaw_angle, pitch_angle, image_url, quality_score, created_at)
                VALUES (?, ?, 0, 'CENTER', 0.0, 0.0, ?, 1.0, datetime('now','localtime'))
            """, (stu["id"], sch_id, f"/uploads/faces/{sch_id}/{s_code}/sample_0_center.jpg"))

            # Cập nhật trạng thái xác minh Tích Xanh cho user
            conn.execute("""
                UPDATE users SET verified_status='VERIFIED', verification_method='FACE_SCAN',
                       verification_doc_url=?, verification_note='Cập nhật ảnh khuôn mặt hồ sơ thành công',
                       verified_at=datetime('now','localtime')
                WHERE id=?
            """, (avatar_rel_url, uid))

            # Đồng bộ sang edge/data/faces nếu có
            edge_face_dir = EDGE_DATA_DIR / "faces"
            if edge_face_dir.parent.exists():
                edge_face_dir.mkdir(parents=True, exist_ok=True)
                try:
                    shutil.copy2(str(avatar_path), str(edge_face_dir / f"{s_code}.jpg"))
                    cache_npz = edge_face_dir.parent / "faces_embeddings.npz"
                    if cache_npz.exists():
                        cache_npz.unlink()
                except Exception as ex:
                    log.warning(f"Could not sync avatar to edge: {ex}")

        conn.commit()
        return {
            "status": "success",
            "message": "Cập nhật ảnh đại diện hồ sơ thành công!",
            "avatar_url": avatar_rel_url
        }
    finally:
        conn.close()


# ─────────────────────────────────────────────────
# OTP — Request
# ─────────────────────────────────────────────────
@router.post("/verify/request-otp")
async def request_otp(req: OtpRequest, request: Request, current: dict | None = Depends(get_current_user_optional)):
    check_rate_limit(f"otp_req:{get_client_ip(request)}:{req.target}", max_calls=3, window_seconds=300)
    otp_code  = "".join([str(secrets.randbelow(10)) for _ in range(OTP_LENGTH)])
    expires   = (datetime.now() + timedelta(minutes=OTP_EXPIRE_MINUTES)).isoformat()
    user_id   = current["user_id"] if current else None

    conn = get_db()
    try:
        conn.execute("""
            INSERT INTO verification_otps (user_id, school_id, target, otp_code, otp_type, expires_at)
            VALUES (?,?,?,?,?,?)
        """, (user_id, req.school_id, req.target, otp_code, req.otp_type, expires))
        conn.commit()

        response = {
            "status": "success",
            "message": f"Mã OTP đã được gửi đến {req.target}. Có hiệu lực {OTP_EXPIRE_MINUTES} phút."
        }
        if OTP_DEV_MODE:
            response["dev_otp"] = otp_code   # Only in development!
        return response
    finally:
        conn.close()


# ─────────────────────────────────────────────────
# OTP — Submit & Verify
# ─────────────────────────────────────────────────
@router.post("/verify/submit-otp")
async def submit_otp(req: OtpSubmit, request: Request, current: dict | None = Depends(get_current_user_optional)):
    check_rate_limit(f"otp_sub:{get_client_ip(request)}:{req.target}", max_calls=5, window_seconds=300)
    otp_fail_key = f"otp_fail:{req.school_id}:{req.target.strip()}"
    check_account_lockout(otp_fail_key, max_failures=5, window_seconds=300)
    conn = get_db()
    try:
        now = datetime.now().isoformat()
        otp_row = conn.execute("""
            SELECT * FROM verification_otps
            WHERE school_id=? AND target=?
              AND expires_at > ? AND used_at IS NULL
            ORDER BY created_at DESC LIMIT 1
        """, (req.school_id, req.target, now)).fetchone()

        if not otp_row or not constant_time_equals(req.otp_code.strip(), otp_row["otp_code"]):
            fails = record_auth_failure(otp_fail_key, window_seconds=300)
            if otp_row and fails >= 5:
                conn.execute("UPDATE verification_otps SET used_at='LOCKED_MAX_ATTEMPTS' WHERE id=?", (otp_row["id"],))
                conn.commit()
                log.warning(f"[SECURITY_AUDIT] OTP invalidated after {fails} failed attempts for target {req.target}")
            raise HTTPException(400, "Mã OTP không hợp lệ hoặc đã hết hạn.")
        clear_auth_failures(otp_fail_key)

        # Mark OTP used
        conn.execute("UPDATE verification_otps SET used_at=? WHERE id=?", (now, otp_row["id"]))

        # Update user verified status
        if current:
            conn.execute("""
                UPDATE users SET
                    verified_status='VERIFIED',
                    verification_method='OTP_PHONE',
                    verification_note='Đã xác thực OTP số điện thoại chính chủ',
                    verified_at=datetime('now','localtime')
                WHERE id=? AND school_id=?
            """, (current["user_id"], current["school_id"]))
        else:
            # Update by phone
            conn.execute("""
                UPDATE users SET
                    verified_status='VERIFIED',
                    verification_method='OTP_PHONE',
                    verification_note='Đã xác thực OTP số điện thoại chính chủ',
                    verified_at=datetime('now','localtime')
                WHERE school_id=? AND phone=?
            """, (req.school_id, req.target))

        conn.commit()
        return {"status": "success", "message": "Xác thực OTP thành công! Tài khoản đã được cấp Tích Xanh."}
    finally:
        conn.close()


# ─────────────────────────────────────────────────
# ID CARD — Submit for review
# ─────────────────────────────────────────────────
@router.post("/verify/submit-id-card")
async def submit_id_card(req: IDCardSubmit, current: dict = Depends(get_current_user)):
    try:
        img_bytes, ext = decode_and_validate_image_b64(req.doc_data_url)
    except ValueError as exc:
        raise HTTPException(422, str(exc))

    conn = get_db()
    try:
        from app.core.crypto import write_private_file
        fname = f"idcard_{current['user_id']}_{int(datetime.now().timestamp())}.{ext}"
        fpath = UPLOAD_DIR / fname
        # Mã hóa AES-256-GCM giấy tờ tùy thân (CCCD/Thẻ HS) khi lưu trên ổ cứng VPS
        write_private_file(fpath, img_bytes, encrypt=True)

        doc_url = f"/uploads/{fname}"

        conn.execute("""
            UPDATE users SET
                verified_status='PENDING_REVIEW',
                verification_method='ID_CARD',
                verification_doc_url=?,
                verification_note=?
            WHERE id=? AND school_id=?
        """, (doc_url, req.note or f"Nộp {req.doc_type} chờ GVCN xét duyệt", current["user_id"], current["school_id"]))
        conn.commit()

        return {"status": "success", "message": "Đã gửi hồ sơ. GVCN/Nhà trường sẽ xét duyệt trong 24-48 giờ."}
    finally:
        conn.close()


# ─────────────────────────────────────────────────
# PENDING LIST  (TEACHER / HEADMASTER only)
# ─────────────────────────────────────────────────
@router.get("/verify/pending-list")
async def pending_list(school_id: int, current: dict = Depends(require_role("TEACHER", "INSPECTOR", "HEADMASTER"))):
    if current.get("role") not in ("ADMIN", "PLATFORM_ADMIN") and current.get("school_id") != school_id:
        raise HTTPException(403, "Không thuộc trường này.")
    conn = get_db()
    try:
        rows = conn.execute("""
            SELECT id, full_name, username, phone, email, role,
                   verified_status, verification_method, verification_doc_url, verification_note, created_at
            FROM users
            WHERE school_id=? AND verified_status='PENDING_REVIEW'
            ORDER BY created_at DESC
        """, (school_id,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ─────────────────────────────────────────────────
# APPROVE  (TEACHER / HEADMASTER only)
# ─────────────────────────────────────────────────
@router.post("/verify/approve")
async def approve_verification(req: ApproveVerification, current: dict = Depends(require_role("TEACHER", "INSPECTOR", "HEADMASTER"))):
    if req.status not in ("VERIFIED", "REJECTED"):
        raise HTTPException(422, "status phải là VERIFIED hoặc REJECTED.")
    conn = get_db()
    try:
        if current.get("role") in ("ADMIN", "PLATFORM_ADMIN"):
            target = conn.execute("SELECT * FROM users WHERE id=?", (req.user_id,)).fetchone()
        else:
            target = conn.execute("SELECT * FROM users WHERE id=? AND school_id=?", (req.user_id, current["school_id"])).fetchone()
        if not target:
            raise HTTPException(404, "Không tìm thấy tài khoản.")

        target_dict = dict(target)
        target_school_id = target_dict.get("school_id")
        note = req.note or (f"Duyệt bởi {current.get('full_name', 'BGH')}" if req.status == "VERIFIED" else "Ban Giám Hiệu từ chối duyệt")

        if req.status == "VERIFIED":
            conn.execute("""
                UPDATE users SET
                    verified_status='VERIFIED',
                    status='ACTIVE',
                    login_approved=1,  -- đã được BGH duyệt gia nhập => không phải duyệt đăng nhập lần nữa
                    login_approved_at=datetime('now','localtime'),
                    verification_note=?,
                    verified_at=datetime('now','localtime'),
                    updated_at=datetime('now','localtime')
                WHERE id=?
            """, (note, req.user_id))

            # Active student record if user is student
            if target_dict.get("role") == "STUDENT" and target_school_id:
                existing_stu = conn.execute("SELECT id FROM students WHERE user_id=?", (req.user_id,)).fetchone()
                if existing_stu:
                    conn.execute("UPDATE students SET is_active=1, is_deleted=0, school_id=? WHERE id=?", (target_school_id, existing_stu["id"]))
                else:
                    code = target_dict.get("student_code") or target_dict.get("user_code") or generate_role_code(conn, target_school_id, "STUDENT")
                    qr_token = f"QR-{code}-{secrets.token_hex(4).upper()}"
                    conn.execute("""
                        INSERT INTO students (user_id, school_id, student_code, full_name, dob, parent_phone, qr_token, current_points, is_active)
                        VALUES (?, ?, ?, ?, ?, ?, ?, 100, 1)
                    """, (req.user_id, target_school_id, code, target_dict["full_name"], target_dict.get("dob"), target_dict.get("phone"), qr_token))

            # Sync parent links if user is parent
            elif target_dict.get("role") == "PARENT" and target_school_id and target_dict.get("phone"):
                matched_students = conn.execute("SELECT id FROM students WHERE school_id=? AND parent_phone=?", (target_school_id, target_dict["phone"])).fetchall()
                for s in matched_students:
                    conn.execute("""
                        INSERT OR IGNORE INTO parent_student_links (parent_user_id, student_id, school_id, relation_name, verified_status, verified_at)
                        VALUES (?, ?, ?, 'Phụ huynh', 'VERIFIED', datetime('now','localtime'))
                    """, (req.user_id, s["id"], target_school_id))

            conn.commit()
            return {"status": "success", "message": f"Đã phê duyệt thành công cho {target_dict['full_name']}"}

        else: # REJECTED
            if target_dict.get("verification_method") == "JOIN_REQUEST":
                # Free candidate from school so they can re-apply
                conn.execute("""
                    UPDATE users SET
                        school_id=NULL,
                        verified_status='UNVERIFIED',
                        verification_method=NULL,
                        verification_note=?,
                        updated_at=datetime('now','localtime')
                    WHERE id=?
                """, (note, req.user_id))
                if target_school_id:
                    conn.execute("UPDATE students SET is_active=0, is_deleted=1 WHERE user_id=? AND school_id=?", (req.user_id, target_school_id))
            else:
                conn.execute("""
                    UPDATE users SET
                        verified_status='REJECTED',
                        verification_note=?,
                        updated_at=datetime('now','localtime')
                    WHERE id=?
                """, (note, req.user_id))

            conn.commit()
            return {"status": "success", "message": f"Đã từ chối xét duyệt cho {target_dict['full_name']}"}
    finally:
        conn.close()


# ─────────────────────────────────────────────────
# REFRESH TOKEN
# ─────────────────────────────────────────────────
class RefreshRequest(BaseModel):
    refresh_token: str


@router.post("/refresh")
async def refresh_access_token(req: RefreshRequest):
    """Exchange a valid refresh_token for a new access_token."""
    from app.core.security import decode_refresh_token, create_access_token_with_jti
    from datetime import datetime as _dt

    claims = decode_refresh_token(req.refresh_token)
    if not claims or claims.get("type") != "refresh":
        raise HTTPException(401, "Refresh token không hợp lệ hoặc đã hết hạn.")

    jti = claims.get("jti")
    user_id = claims.get("user_id")

    conn = get_db()
    try:
        # Check token not revoked
        rt_row = conn.execute(
            "SELECT id, revoked_at FROM user_refresh_tokens WHERE jti=? AND user_id=?",
            (jti, user_id)
        ).fetchone()
        if not rt_row or rt_row["revoked_at"]:
            raise HTTPException(401, "Refresh token đã bị thu hồi. Vui lòng đăng nhập lại.")

        # Fetch fresh user data
        user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not user or user["status"] != "ACTIVE":
            raise HTTPException(401, "Tài khoản không hợp lệ hoặc đã bị khóa.")

        # Rotate refresh token: revoke old token and issue a fresh one
        conn.execute(
            "UPDATE user_refresh_tokens SET revoked_at=datetime('now','localtime') WHERE id=?",
            (rt_row["id"],)
        )
        new_rt, new_rt_jti = create_refresh_token(user_id)
        conn.execute("""
            INSERT INTO user_refresh_tokens (user_id, jti, expires_at)
            VALUES (?, ?, datetime('now', '+14 days'))
        """, (user_id, new_rt_jti))
        conn.commit()

        user_dict = dict(user)
        new_token = _make_token(user_dict)
        return {"access_token": new_token, "refresh_token": new_rt, "token_type": "bearer"}
    finally:
        conn.close()


# ─────────────────────────────────────────────────
# LOGOUT — Blacklist current access token
# ─────────────────────────────────────────────────
@router.post("/logout")
async def logout(authorization: str = Header(default="")):
    """Revoke access token — add jti to blacklist."""
    from app.core.security import decode_access_token
    from datetime import datetime as _dt

    if not authorization.startswith("Bearer "):
        return {"status": "ok"}  # already logged out

    token = authorization.removeprefix("Bearer ").strip()
    claims = decode_access_token(token)
    if not claims:
        return {"status": "ok"}  # expired anyway

    jti = claims.get("jti")
    exp = claims.get("exp", 0)
    if not jti:
        return {"status": "ok"}  # old token without jti, just ignore

    from datetime import timezone
    exp_dt = _dt.fromtimestamp(exp, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    conn = get_db()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO token_blacklist (jti, expires_at) VALUES (?, ?)",
            (jti, exp_dt)
        )
        # Also revoke refresh tokens if user_id is present
        user_id = claims.get("user_id")
        if user_id:
            conn.execute(
                "UPDATE user_refresh_tokens SET revoked_at=datetime('now','localtime') WHERE user_id=? AND revoked_at IS NULL",
                (user_id,)
            )
        conn.commit()
    finally:
        conn.close()

    return {"status": "ok", "message": "Đã đăng xuất thành công."}


# ─────────────────────────────────────────────────
# CHANGE PASSWORD (FOR ALL USERS & ADMIN)
# ─────────────────────────────────────────────────
class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str


class AdminResetPasswordRequest(BaseModel):
    user_id: int
    new_password: str = "123456"


@router.post("/change-password")
async def change_password(req: ChangePasswordRequest, current: dict = Depends(get_current_user)):
    """Đổi mật khẩu cho người dùng đang đăng nhập (áp dụng cho mọi vai trò, bao gồm ADMIN)."""
    try:
        validate_password_strength(req.new_password or "")
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    if req.new_password == req.old_password:
        raise HTTPException(400, "Mật khẩu mới không được trùng với mật khẩu cũ.")

    conn = get_db()
    try:
        user_id = current.get("user_id") or current.get("sub")
        role = current.get("role")

        if role in ("ADMIN", "PLATFORM_ADMIN"):
            admin = conn.execute(
                "SELECT * FROM platform_admins WHERE id=? OR email=?",
                (user_id, current.get("email", "admin@stemapp.vn"))
            ).fetchone()
            if not admin:
                raise HTTPException(404, "Không tìm thấy tài khoản quản trị viên.")
            if not verify_password(req.old_password, admin["salt"], admin["password_hash"]):
                raise HTTPException(400, "Mật khẩu cũ không chính xác.")

            new_salt = generate_salt()
            new_hash = hash_password(req.new_password, new_salt)
            conn.execute(
                "UPDATE platform_admins SET password_hash=?, salt=? WHERE id=?",
                (new_hash, new_salt, admin["id"])
            )
            conn.execute(
                "UPDATE user_refresh_tokens SET revoked_at=datetime('now','localtime') WHERE user_id=? AND revoked_at IS NULL",
                (user_id,)
            )
            if current.get("jti") and current.get("exp"):
                from datetime import timezone
                exp_dt = datetime.fromtimestamp(current["exp"], timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                conn.execute("INSERT OR IGNORE INTO token_blacklist (jti, expires_at) VALUES (?, ?)", (current["jti"], exp_dt))
            conn.commit()
            log.info(f"[AUTH] Platform Admin {admin['email']} đổi mật khẩu thành công.")
            return {"status": "success", "message": "Đổi mật khẩu thành công."}

        user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not user:
            raise HTTPException(404, "Không tìm thấy người dùng.")
        if not verify_password(req.old_password, user["salt"], user["password_hash"]):
            raise HTTPException(400, "Mật khẩu cũ không chính xác.")

        new_salt = generate_salt()
        new_hash = hash_password(req.new_password, new_salt)
        conn.execute(
            "UPDATE users SET password_hash=?, salt=?, updated_at=datetime('now','localtime') WHERE id=?",
            (new_hash, new_salt, user_id)
        )
        conn.execute(
            "UPDATE user_refresh_tokens SET revoked_at=datetime('now','localtime') WHERE user_id=? AND revoked_at IS NULL",
            (user_id,)
        )
        if current.get("jti") and current.get("exp"):
            from datetime import timezone
            exp_dt = datetime.fromtimestamp(current["exp"], timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
            conn.execute("INSERT OR IGNORE INTO token_blacklist (jti, expires_at) VALUES (?, ?)", (current["jti"], exp_dt))
        conn.commit()
        log.info(f"[AUTH] User {user['username']} (ID: {user_id}) đổi mật khẩu thành công.")
        return {"status": "success", "message": "Đổi mật khẩu thành công."}
    finally:
        conn.close()


@router.post("/admin-reset-password")
async def admin_reset_password(
    req: AdminResetPasswordRequest,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """Admin hoặc Hiệu trưởng đặt lại mật khẩu cho thành viên."""
    try:
        validate_password_strength(req.new_password or "")
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    conn = get_db()
    try:
        user = conn.execute("SELECT * FROM users WHERE id=?", (req.user_id,)).fetchone()
        if not user:
            raise HTTPException(404, "Không tìm thấy người dùng.")
        if current.get("role") != "ADMIN" and user["school_id"] != current.get("school_id"):
            raise HTTPException(403, "Không có quyền đổi mật khẩu cho người dùng trường khác.")

        new_salt = generate_salt()
        new_hash = hash_password(req.new_password, new_salt)
        conn.execute(
            "UPDATE users SET password_hash=?, salt=?, updated_at=datetime('now','localtime') WHERE id=?",
            (new_hash, new_salt, req.user_id)
        )
        conn.execute(
            "UPDATE user_refresh_tokens SET revoked_at=datetime('now','localtime') WHERE user_id=? AND revoked_at IS NULL",
            (req.user_id,)
        )
        conn.commit()
        return {"status": "success", "message": f"Đã đặt lại mật khẩu cho {user['full_name']} thành công."}
    finally:
        conn.close()


# ─────────────────────────────────────────────────
# FORGOT PASSWORD (OTP BASED RESET)
# ─────────────────────────────────────────────────
def _mask_target(text: str) -> str:
    """Mask email/phone/username for privacy (e.g. 098***035, th***@gmail.com)"""
    if not text:
        return "***"
    text = text.strip()
    if "@" in text:
        parts = text.split("@", 1)
        name, domain = parts[0], parts[1]
        if len(name) <= 2:
            masked_name = name[0] + "***"
        else:
            masked_name = name[:2] + "***" + name[-1]
        return f"{masked_name}@{domain}"
    if text.isdigit() and len(text) >= 8:
        return text[:3] + "****" + text[-3:]
    if len(text) <= 3:
        return text[0] + "***"
    return text[:2] + "***" + text[-2:]


def _normalize_phone_vn(val: str) -> str:
    """Chuẩn hóa số điện thoại Việt Nam (loại bỏ dấu cách, chuyển +84 / 84 thành 0)."""
    import re
    cleaned = re.sub(r"[\s\-\.\(\)]", "", str(val or "").strip())
    if cleaned.startswith("+84"):
        cleaned = "0" + cleaned[3:]
    elif cleaned.startswith("84") and len(cleaned) >= 11:
        cleaned = "0" + cleaned[2:]
    return cleaned


@router.post("/forgot-password/request-otp")
async def forgot_password_request_otp(req: ForgotPasswordRequest, request: Request):
    """
    Gửi mã OTP xác thực phục hồi mật khẩu qua Số điện thoại đăng ký (hoặc Email/Tên đăng nhập).
    Chỉ cần nhập số điện thoại đăng nhập là hệ thống tự động tìm tài khoản và gửi mã OTP về điện thoại.
    """
    identity_clean = req.identity.strip()
    if not identity_clean:
        raise HTTPException(400, "Vui lòng nhập Số điện thoại hoặc Tên đăng nhập.")

    check_rate_limit(f"forgot_pwd_req:{get_client_ip(request)}:{identity_clean.lower()}", max_calls=5, window_seconds=300)

    conn = get_db()
    try:
        identity_lower = identity_clean.lower()
        phone_norm = _normalize_phone_vn(identity_clean)
        user_row = None
        is_platform_admin = False

        # 1. Kiểm tra tài khoản Platform Admin
        if identity_lower in ("admin", "admin@stemapp.vn"):
            admin_row = conn.execute(
                "SELECT * FROM platform_admins WHERE email='admin@stemapp.vn' OR email=?",
                (identity_clean,)
            ).fetchone()
            if admin_row:
                is_platform_admin = True
                user_row = dict(admin_row)
                target_contact = user_row.get("phone") or user_row.get("email") or "admin@stemapp.vn"
                admin_u = conn.execute("SELECT id, school_id FROM users WHERE username='admin'").fetchone()
                if admin_u:
                    user_id = admin_u["id"]
                    target_school_id = admin_u["school_id"] or 10
                else:
                    user_id = None
                    sch = conn.execute("SELECT id FROM schools ORDER BY id ASC LIMIT 1").fetchone()
                    target_school_id = sch["id"] if sch else 10
            else:
                u = conn.execute("SELECT * FROM users WHERE username='admin'").fetchone()
                if u:
                    user_row = dict(u)
                    target_contact = user_row.get("phone") or user_row.get("email") or "admin@stemapp.vn"
                    user_id = user_row["id"]
                    target_school_id = user_row.get("school_id") or 10

        # 2. Tìm người dùng trong users (theo phone, phone_norm, username, email)
        if not user_row:
            query = """
                SELECT * FROM users
                WHERE status='ACTIVE' AND (phone=? OR phone=? OR username=? OR email=?)
            """
            params = [identity_clean, phone_norm, identity_clean, identity_clean]
            if req.school_id:
                query += " AND school_id=?"
                params.append(req.school_id)

            candidates = conn.execute(query, tuple(params)).fetchall()

            if not candidates:
                # Tìm lại toàn hệ thống bỏ qua school_id
                candidates = conn.execute("""
                    SELECT * FROM users
                    WHERE status='ACTIVE' AND (phone=? OR phone=? OR username=? OR email=?)
                """, (identity_clean, phone_norm, identity_clean, identity_clean)).fetchall()

            # Nếu chưa thấy, tìm trong bảng students (dành cho học sinh/phụ huynh tra cứu theo SĐT phụ huynh)
            if not candidates:
                stu = conn.execute("""
                    SELECT s.user_id FROM students s
                    WHERE (s.parent_phone=? OR s.parent_phone=? OR s.student_code=?)
                      AND s.is_deleted=0 AND s.user_id IS NOT NULL
                    LIMIT 1
                """, (identity_clean, phone_norm, identity_clean)).fetchone()
                if stu and stu["user_id"]:
                    stu_user = conn.execute("SELECT * FROM users WHERE id=? AND status='ACTIVE'", (stu["user_id"],)).fetchone()
                    if stu_user:
                        candidates = [stu_user]

            if not candidates:
                raise HTTPException(404, "Không tìm thấy tài khoản nào liên kết với số điện thoại này. Vui lòng kiểm tra lại.")

            user_row = dict(candidates[0])
            user_id = user_row["id"]
            target_school_id = user_row.get("school_id")
            if not target_school_id:
                first_sch = conn.execute("SELECT id FROM schools ORDER BY id ASC LIMIT 1").fetchone()
                target_school_id = first_sch["id"] if first_sch else 10

            target_contact = user_row.get("phone") or phone_norm or user_row.get("email") or user_row.get("username")

        # 3. Tạo mã OTP ngẫu nhiên 6 chữ số
        otp_code = "".join([str(secrets.randbelow(10)) for _ in range(OTP_LENGTH)])
        expires = (datetime.now() + timedelta(minutes=OTP_EXPIRE_MINUTES)).isoformat()

        # Lưu vào verification_otps (ghi cả phone_norm và identity để tra cứu thuận tiện)
        conn.execute("""
            INSERT INTO verification_otps (user_id, school_id, target, otp_code, otp_type, expires_at)
            VALUES (?, ?, ?, ?, 'FORGOT_PASSWORD', ?)
        """, (user_id, target_school_id, phone_norm, otp_code, expires))
        conn.commit()

        masked = _mask_target(target_contact)
        response_data = {
            "status": "success",
            "message": f"Mã xác thực OTP đã được gửi về số điện thoại {masked}. Có hiệu lực trong {OTP_EXPIRE_MINUTES} phút.",
            "target_masked": masked,
            "school_id": target_school_id,
            "identity": identity_clean,
        }

        # Trong chế độ phát triển (DEV_MODE), trả về dev_otp để người dùng thử nghiệm nhanh
        if OTP_DEV_MODE:
            response_data["dev_otp"] = otp_code

        log.info(f"[FORGOT-PASSWORD] OTP generated for identity: {masked} (User ID: {user_id})")
        return response_data
    finally:
        conn.close()


@router.post("/forgot-password/reset")
async def forgot_password_reset(req: ResetPasswordWithOtpRequest, request: Request):
    """Xác thực mã OTP và đặt lại mật khẩu mới cho tài khoản."""
    identity_clean = req.identity.strip()
    otp_clean = req.otp_code.strip()
    new_password = req.new_password.strip()

    if not identity_clean or not otp_clean:
        raise HTTPException(400, "Vui lòng nhập đầy đủ số điện thoại và mã OTP.")

    try:
        validate_password_strength(new_password)
    except ValueError as exc:
        raise HTTPException(400, str(exc))

    check_rate_limit(f"forgot_pwd_reset:{get_client_ip(request)}", max_calls=10, window_seconds=300)
    otp_fail_key = f"forgot_otp_fail:{identity_clean.lower()}"
    check_account_lockout(otp_fail_key, max_failures=5, window_seconds=300)

    conn = get_db()
    try:
        identity_lower = identity_clean.lower()
        phone_norm = _normalize_phone_vn(identity_clean)
        user_row = None
        is_platform_admin = False

        if identity_lower in ("admin", "admin@stemapp.vn"):
            admin_row = conn.execute(
                "SELECT * FROM platform_admins WHERE email='admin@stemapp.vn' OR email=?",
                (identity_clean,)
            ).fetchone()
            if admin_row:
                is_platform_admin = True
                user_row = dict(admin_row)
            else:
                u = conn.execute("SELECT * FROM users WHERE username='admin'").fetchone()
                if u:
                    user_row = dict(u)

        if not user_row:
            query = """
                SELECT * FROM users
                WHERE status='ACTIVE' AND (phone=? OR phone=? OR username=? OR email=?)
            """
            params = [identity_clean, phone_norm, identity_clean, identity_clean]
            if req.school_id:
                query += " AND school_id=?"
                params.append(req.school_id)

            candidates = conn.execute(query, tuple(params)).fetchall()
            if not candidates:
                candidates = conn.execute("""
                    SELECT * FROM users
                    WHERE status='ACTIVE' AND (phone=? OR phone=? OR username=? OR email=?)
                """, (identity_clean, phone_norm, identity_clean, identity_clean)).fetchall()

            if not candidates:
                stu = conn.execute("""
                    SELECT s.user_id FROM students s
                    WHERE (s.parent_phone=? OR s.parent_phone=? OR s.student_code=?)
                      AND s.is_deleted=0 AND s.user_id IS NOT NULL
                    LIMIT 1
                """, (identity_clean, phone_norm, identity_clean)).fetchone()
                if stu and stu["user_id"]:
                    stu_user = conn.execute("SELECT * FROM users WHERE id=? AND status='ACTIVE'", (stu["user_id"],)).fetchone()
                    if stu_user:
                        candidates = [stu_user]

            if not candidates:
                raise HTTPException(404, "Không tìm thấy tài khoản người dùng.")

            user_row = dict(candidates[0])

        user_id = user_row["id"]

        # Kiểm tra OTP hợp lệ và chưa sử dụng
        now = datetime.now().isoformat()
        otp_row = conn.execute("""
            SELECT * FROM verification_otps
            WHERE (user_id=? OR target=? OR target=? OR target=?)
              AND otp_type='FORGOT_PASSWORD'
              AND expires_at > ?
              AND used_at IS NULL
            ORDER BY id DESC LIMIT 1
        """, (user_id, identity_lower, identity_clean, phone_norm, now)).fetchone()

        if not otp_row or not constant_time_equals(otp_clean, otp_row["otp_code"]):
            fails = record_auth_failure(otp_fail_key, window_seconds=300)
            if otp_row and fails >= 5:
                conn.execute("UPDATE verification_otps SET used_at='LOCKED_MAX_ATTEMPTS' WHERE id=?", (otp_row["id"],))
                conn.commit()
                log.warning(f"[SECURITY_AUDIT] Forgot-password OTP invalidated after {fails} failed attempts for user {user_id}")
            raise HTTPException(400, "Mã OTP không chính xác hoặc đã hết hạn. Vui lòng lấy mã mới.")
        clear_auth_failures(otp_fail_key)

        # Hash mật khẩu mới an toàn bằng PBKDF2 salt
        new_salt = generate_salt()
        new_hash = hash_password(new_password, new_salt)

        if is_platform_admin:
            conn.execute(
                "UPDATE platform_admins SET password_hash=?, salt=? WHERE email='admin@stemapp.vn' OR id=?",
                (new_hash, new_salt, user_id)
            )
            conn.execute(
                "UPDATE users SET password_hash=?, salt=? WHERE username='admin'",
                (new_hash, new_salt)
            )
        else:
            conn.execute("""
                UPDATE users SET
                    password_hash=?,
                    salt=?,
                    updated_at=datetime('now','localtime')
                WHERE id=?
            """, (new_hash, new_salt, user_id))

        # Đánh dấu OTP đã sử dụng
        conn.execute("UPDATE verification_otps SET used_at=? WHERE id=?", (now, otp_row["id"]))

        # Hủy toàn bộ refresh token cũ để buộc đăng nhập lại
        conn.execute("""
            UPDATE user_refresh_tokens
            SET revoked_at=datetime('now','localtime')
            WHERE user_id=? AND revoked_at IS NULL
        """, (user_id,))

        conn.commit()
        log.info(f"[FORGOT-PASSWORD] Password reset successful for user {user_row.get('username', identity_clean)} (ID: {user_id})")

        return {
            "status": "success",
            "message": "Đặt lại mật khẩu thành công! Bạn có thể sử dụng mật khẩu mới để đăng nhập."
        }
    finally:
        conn.close()



