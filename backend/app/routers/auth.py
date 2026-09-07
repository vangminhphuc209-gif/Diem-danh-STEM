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
import json, secrets, logging
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Depends, Header, Request
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.core.security import (
    generate_salt, hash_password, verify_password,
    create_access_token, decode_access_token,
    create_access_token_with_jti, create_refresh_token
)
from app.core.deps import get_current_user, get_current_user_optional, require_role
from app.config import OTP_EXPIRE_MINUTES, OTP_LENGTH, OTP_DEV_MODE
from app.core.rate_limit import check_rate_limit, get_client_ip
from app.core.code_generator import generate_role_code, get_role_prefix

router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])
log    = logging.getLogger("stem.auth")


# ─────────────────────────────────────────────────
# PYDANTIC MODELS
# ─────────────────────────────────────────────────
class RegisterRequest(BaseModel):
    school_id:    int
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
@router.post("/register")
async def register(req: RegisterRequest):
    conn = get_db()
    try:
        # 1. Validate school exists
        school = conn.execute("SELECT * FROM schools WHERE id=? AND status='ACTIVE'", (req.school_id,)).fetchone()
        if not school:
            raise HTTPException(404, "Không tìm thấy trường học hoặc trường đang tạm ngưng.")

        # 2. Parse school form_config and validate required fields
        form_cfg = json.loads(school["form_config"] or "{}")
        role_cfg = form_cfg.get(req.role.lower(), {})

        if role_cfg.get("require_phone") and not req.phone:
            raise HTTPException(422, f"Trường {school['name']} yêu cầu bắt buộc nhập Số Điện Thoại cho vai trò {req.role}.")
        # NOTE: Do NOT require user/student to manually invent a code; system automatically generates unique role-based code.
        if role_cfg.get("require_invite_code") and req.role in ("TEACHER", "INSPECTOR"):
            valid_code = school["teacher_invite_code"] if req.role == "TEACHER" else school["inspector_invite_code"]
            if req.invite_code != valid_code:
                raise HTTPException(422, "Mã mời không đúng hoặc đã hết hạn. Liên hệ Ban Giám Hiệu.")
        if req.role == "HEADMASTER" and req.invite_code != school["bgh_invite_code"]:
            raise HTTPException(422, "Mã mời Ban Giám Hiệu không đúng.")

        # 3. Check duplicate username & phone
        dup = conn.execute(
            "SELECT id FROM users WHERE school_id=? AND (username=? OR (phone=? AND phone IS NOT NULL))",
            (req.school_id, req.username, req.phone)
        ).fetchone()
        if dup:
            raise HTTPException(409, "Tên đăng nhập hoặc Số điện thoại đã được đăng ký trong trường này.")

        # 4. Determine verified_status via auto-match
        verified_status     = "UNVERIFIED"
        verification_method = None
        verification_note   = None

        if req.role == "STUDENT" and req.student_code:
            hs = conn.execute(
                "SELECT id FROM students WHERE school_id=? AND student_code=? AND (parent_phone=? OR parent_phone IS NULL)",
                (req.school_id, req.student_code, req.phone)
            ).fetchone()
            if hs:
                verified_status     = "VERIFIED"
                verification_method = "AUTO_MATCH"
                verification_note   = f"Khớp danh bộ: Mã HS {req.student_code}"

        if req.role == "PARENT" and req.phone:
            hs_linked = conn.execute(
                "SELECT id FROM students WHERE school_id=? AND parent_phone=?",
                (req.school_id, req.phone)
            ).fetchone()
            if hs_linked:
                verified_status     = "VERIFIED"
                verification_method = "AUTO_MATCH"
                verification_note   = "SĐT khớp với danh bộ phụ huynh"

        if req.role == "TEACHER" and req.invite_code == school["teacher_invite_code"]:
            verified_status     = "VERIFIED"
            verification_method = "INVITE_CODE"
            verification_note   = "Mã mời GVCN hợp lệ"

        if req.role == "INSPECTOR" and req.invite_code == school["inspector_invite_code"]:
            verified_status     = "VERIFIED"
            verification_method = "INVITE_CODE"
            verification_note   = "Mã mời Giám Thị hợp lệ"

        if req.role == "HEADMASTER" and req.invite_code == school["bgh_invite_code"]:
            verified_status     = "VERIFIED"
            verification_method = "INVITE_CODE"
            verification_note   = "Mã mời Ban Giám Hiệu hợp lệ"

        # 5. Automatically generate unique code for the user based on role:
        # STUDENT -> HS{school_id:02d}-{seq:04d}
        # TEACHER -> GV{school_id:02d}-{seq:04d}
        # PARENT  -> PH{school_id:02d}-{seq:04d}
        # INSPECTOR -> GT{school_id:02d}-{seq:04d}
        # HEADMASTER -> HT{school_id:02d}-{seq:04d}
        # ADMIN -> QT{school_id:02d}-{seq:04d}
        if req.role == "STUDENT":
            if req.student_code and req.student_code.strip():
                user_code = req.student_code.strip().upper()
            else:
                user_code = generate_role_code(conn, req.school_id, "STUDENT")
            student_code = user_code
        else:
            user_code = generate_role_code(conn, req.school_id, req.role)
            student_code = None

        # 6. Create user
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
            req.full_name, req.dob, req.role, "ACTIVE",
            verified_status, verification_method, verification_note,
            user_code, student_code, req.class_name
        ))
        user_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

        # If student, link or create record in students table
        if req.role == "STUDENT":
            existing_stu = conn.execute("SELECT id FROM students WHERE school_id=? AND student_code=?", (req.school_id, student_code)).fetchone()
            if not existing_stu:
                qr_token = f"QR-{student_code}-{secrets.token_hex(4).upper()}"
                conn.execute("""
                    INSERT INTO students (user_id, school_id, student_code, full_name, dob, parent_phone, qr_token, current_points, is_active)
                    VALUES (?,?,?,?,?,?,?,100,1)
                """, (user_id, req.school_id, student_code, req.full_name, req.dob, req.phone, qr_token))
            else:
                conn.execute("UPDATE students SET user_id=? WHERE id=?", (user_id, existing_stu["id"]))

        conn.commit()

        user_row = dict(conn.execute(
            "SELECT * FROM users WHERE id=?", (user_id,)
        ).fetchone())

        token = _make_token(user_row)
        role_label = {
            "STUDENT": "Mã Học Sinh (Mã HS)",
            "TEACHER": "Mã Giáo Viên (Mã GV)",
            "PARENT": "Mã Phụ Huynh (Mã PH)",
            "INSPECTOR": "Mã Giám Thị (Mã GT)",
            "HEADMASTER": "Mã Ban Giám Hiệu (Mã HT)",
            "ADMIN": "Mã Quản Trị Viên (Mã QT)"
        }.get(req.role, f"Mã Định Danh ({get_role_prefix(req.role)})")

        return {
            "status": "success",
            "message": f"Đăng ký thành công! {role_label} của bạn: {user_code}",
            "user_code": user_code,
            "student_code": student_code or user_code,
            "access_token": token,
            "user": _user_to_profile(user_row)
        }
    finally:
        conn.close()


# ─────────────────────────────────────────────────
# LOGIN
# ─────────────────────────────────────────────────
@router.post("/login")
async def login(req: LoginRequest, request: Request):
    check_rate_limit(f"login:{get_client_ip(request)}", max_calls=30, window_seconds=60)
    conn = get_db()
    try:
        username_lower = req.username_or_phone.strip().lower()

        # ── Platform Admin login (tra cứu database, không hardcode password) ──
        if username_lower in ("admin", "admin@stemapp.vn"):
            admin = conn.execute(
                "SELECT * FROM platform_admins WHERE (email=? OR email=?) AND is_active=1",
                ("admin@stemapp.vn", req.username_or_phone.strip())
            ).fetchone()

            if not admin or not verify_password(req.password, admin["salt"], admin["password_hash"]):
                raise HTTPException(401, "Tài khoản hoặc mật khẩu Quản Trị Viên không đúng.")

            admin_user = {
                "id":                  admin["id"],
                "school_id":           req.school_id or 1,
                "username":            "admin",
                "email":               admin["email"],
                "role":                "ADMIN",
                "full_name":           admin["full_name"],
                "status":              "ACTIVE",
                "verified_status":     "VERIFIED",
                "verification_method": "MASTER_KEY",
                "verification_note":   "Tài khoản Quản Trị Tối Cao — Toàn Quyền Hệ Thống"
            }
            rt, rt_jti = create_refresh_token(admin["id"])
            conn.execute("""
                INSERT INTO user_refresh_tokens (user_id, jti, expires_at)
                VALUES (?, ?, datetime('now', '+14 days'))
            """, (admin["id"], rt_jti))
            conn.commit()
            return {
                "status":        "success",
                "message":       "Đăng nhập thành công với vai trò Quản Trị Viên Toàn Quyền.",
                "access_token":  _make_token(admin_user),
                "refresh_token": rt,
                "token_type":    "bearer",
                "user":          admin_user
            }

        # ── school_id bắt buộc cho user thường ──
        if req.school_id is None:
            raise HTTPException(422, "Vui lòng chọn trường học trước khi đăng nhập.")

        row = conn.execute("""
            SELECT * FROM users
            WHERE school_id=? AND status='ACTIVE'
              AND (username=? OR phone=? OR email=?)
        """, (req.school_id, req.username_or_phone, req.username_or_phone, req.username_or_phone)).fetchone()

        if not row or not verify_password(req.password, row["salt"], row["password_hash"]):
            raise HTTPException(401, "Tên đăng nhập hoặc Mật khẩu không đúng.")

        user_row = dict(row)
        conn.execute("UPDATE users SET last_login_at=datetime('now','localtime') WHERE id=?", (user_row["id"],))
        rt, rt_jti = create_refresh_token(user_row["id"])
        conn.execute("""
            INSERT INTO user_refresh_tokens (user_id, jti, expires_at)
            VALUES (?, ?, datetime('now', '+14 days'))
        """, (user_row["id"], rt_jti))
        conn.commit()

        return {
            "status":        "success",
            "message":       "Đăng nhập thành công.",
            "access_token":  _make_token(user_row),
            "refresh_token": rt,
            "token_type":    "bearer",
            "user":          _user_to_profile(user_row)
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
        return {
            "status": "success",
            "user": {
                "id": current.get("user_id", 999999),
                "school_id": current.get("school_id", 1),
                "username": current.get("username", "admin"),
                "email": current.get("email", "admin@stemapp.vn"),
                "role": "ADMIN",
                "full_name": current.get("full_name", "👑 Quản Trị Viên Hệ Thống (Master Admin)"),
                "verified_status": "VERIFIED",
                "verification_method": "MASTER_KEY",
                "verification_note": "Tài khoản Quản Trị Tối Cao — Toàn Quyền Hệ Thống"
            }
        }

    conn = get_db()
    try:
        row = conn.execute(
            "SELECT * FROM users WHERE id=? AND school_id=?",
            (current["user_id"], current["school_id"])
        ).fetchone()
        if not row:
            raise HTTPException(404, "Không tìm thấy tài khoản.")
        return {"status": "success", "user": _user_to_profile(dict(row))}
    finally:
        conn.close()


# ─────────────────────────────────────────────────
# OTP — Request
# ─────────────────────────────────────────────────
@router.post("/verify/request-otp")
async def request_otp(req: OtpRequest, current: dict | None = Depends(get_current_user_optional)):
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
async def submit_otp(req: OtpSubmit, current: dict | None = Depends(get_current_user_optional)):
    conn = get_db()
    try:
        now = datetime.now().isoformat()
        otp_row = conn.execute("""
            SELECT * FROM verification_otps
            WHERE school_id=? AND target=? AND otp_code=?
              AND expires_at > ? AND used_at IS NULL
            ORDER BY created_at DESC LIMIT 1
        """, (req.school_id, req.target, req.otp_code, now)).fetchone()

        if not otp_row:
            raise HTTPException(400, "Mã OTP không hợp lệ hoặc đã hết hạn.")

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
    conn = get_db()
    try:
        # Save doc_data_url as a file (in uploads dir)
        import base64, os
        from app.config import UPLOAD_DIR
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

        ext = "jpg"
        if ";base64," in req.doc_data_url:
            mime_part = req.doc_data_url.split(";")[0].split("/")[-1]
            if mime_part in ("png", "jpg", "jpeg", "webp"):
                ext = mime_part
            raw = req.doc_data_url.split(",", 1)[1]
        else:
            raw = req.doc_data_url

        fname    = f"idcard_{current['user_id']}_{int(datetime.now().timestamp())}.{ext}"
        fpath    = UPLOAD_DIR / fname
        with open(fpath, "wb") as f:
            f.write(base64.b64decode(raw + "=="))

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
    if current["school_id"] != school_id:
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
        target = conn.execute("SELECT * FROM users WHERE id=? AND school_id=?", (req.user_id, current["school_id"])).fetchone()
        if not target:
            raise HTTPException(404, "Không tìm thấy tài khoản.")
        conn.execute("""
            UPDATE users SET
                verified_status=?,
                verification_note=?,
                verified_at=datetime('now','localtime')
            WHERE id=?
        """, (req.status, req.note or f"Duyệt bởi {current['full_name']}", req.user_id))
        conn.commit()
        label = "Tích Xanh" if req.status == "VERIFIED" else "Từ Chối"
        return {"status": "success", "message": f"Đã cập nhật: {label} cho {target['full_name']}"}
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

        user_dict = dict(user)
        new_token, new_jti = create_access_token_with_jti({
            "sub":            str(user_dict["id"]),
            "user_id":        user_dict["id"],
            "school_id":      user_dict["school_id"],
            "username":       user_dict["username"],
            "role":           user_dict["role"],
            "full_name":      user_dict["full_name"],
            "verified_status": user_dict.get("verified_status", "UNVERIFIED"),
        })
        return {"access_token": new_token, "token_type": "bearer"}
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

