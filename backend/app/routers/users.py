"""
app/routers/users.py — Quản lý Thành Viên & Phân Quyền Trường Học
Cung cấp API cho Hiệu Trưởng (HEADMASTER) và Ban Quản Trị:
- Xem danh sách thành viên trong trường (Giáo viên, Giám thị, Phụ huynh, Học sinh).
- Chủ động thay đổi thông tin: Số điện thoại, Email, Họ tên, Ngày sinh, Giới tính, Trạng thái hoạt động, Vai trò.
- Kiểm soát phân quyền: Hiệu trưởng chỉ có quyền chỉnh sửa tài khoản thuộc các vai trò cấp dưới (TEACHER, INSPECTOR, PARENT, STUDENT).
- Tự động đồng bộ số điện thoại và họ tên sang hồ sơ học sinh / liên kết phụ huynh.
"""
import re
import secrets
import string
import logging
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.database import get_db
from app.core.deps import get_current_user, require_role
from app.core.security import generate_salt, hash_password, validate_password_strength

router = APIRouter(prefix="/api/v1/s/{school_id}/users", tags=["School Users"])
log = logging.getLogger("stem.users")

SUBORDINATE_ROLES = {"TEACHER", "INSPECTOR", "PARENT", "STUDENT"}
MANAGEMENT_ROLES = {"HEADMASTER", "ADMIN", "PLATFORM_ADMIN"}


class UpdateSchoolUserRequest(BaseModel):
    full_name:   Optional[str] = None
    phone:       Optional[str] = None
    email:       Optional[str] = None
    dob:         Optional[str] = None
    gender:      Optional[str] = None
    role:        Optional[str] = None
    status:      Optional[str] = None  # ACTIVE | SUSPENDED | PENDING_APPROVAL
    class_name:  Optional[str] = None
    grade_level: Optional[int] = None
    note:        Optional[str] = None


class ResetUserPasswordRequest(BaseModel):
    new_password: str


class ToggleUserStatusRequest(BaseModel):
    status: Optional[str] = None  # ACTIVE | SUSPENDED (hoặc None để tự đảo trạng thái)


class BulkDeleteUsersRequest(BaseModel):
    user_ids: List[int]


class DeleteAllUsersRequest(BaseModel):
    confirm: bool = False
    role: Optional[str] = None  # None / ALL | STUDENT | TEACHER | PARENT | INSPECTOR | HEADMASTER


class GenerateGradeAccountsRequest(BaseModel):
    grade_level: int = 10
    class_id: Optional[int] = None
    reset_existing_passwords: bool = False
    default_password: Optional[str] = None


def _delete_user_safely(conn, user_id: int):
    """Xóa sạch dữ liệu liên kết và tài khoản người dùng khỏi database an toàn."""
    # Xóa các bản ghi phụ thuộc trực tiếp
    conn.execute("DELETE FROM user_refresh_tokens WHERE user_id=?", (user_id,))
    conn.execute("DELETE FROM verification_otps WHERE user_id=?", (user_id,))
    conn.execute("DELETE FROM parent_student_links WHERE parent_user_id=?", (user_id,))
    conn.execute("DELETE FROM post_likes WHERE user_id=?", (user_id,))
    conn.execute("DELETE FROM post_comments WHERE user_id=?", (user_id,))

    # Gỡ liên kết tham chiếu ở các bảng nghiệp vụ để giữ toàn vẹn lịch sử trường học
    conn.execute("UPDATE posts SET author_id=NULL WHERE author_id=?", (user_id,))
    conn.execute("UPDATE classes SET homeroom_teacher_id=NULL WHERE homeroom_teacher_id=?", (user_id,))
    conn.execute("UPDATE students SET user_id=NULL WHERE user_id=?", (user_id,))
    conn.execute("UPDATE students SET face_approved_by=NULL WHERE face_approved_by=?", (user_id,))
    conn.execute("UPDATE attendance_logs SET handled_by=NULL WHERE handled_by=?", (user_id,))
    conn.execute("UPDATE disputes SET resolver_id=NULL WHERE resolver_id=?", (user_id,))
    conn.execute("UPDATE leave_requests SET parent_user_id=NULL WHERE parent_user_id=?", (user_id,))
    conn.execute("UPDATE leave_requests SET approved_by=NULL WHERE approved_by=?", (user_id,))
    conn.execute("UPDATE discipline_scores SET inspector_id=NULL WHERE inspector_id=?", (user_id,))
    conn.execute("UPDATE biometric_consent_records SET parent_user_id=NULL WHERE parent_user_id=?", (user_id,))

    conn.execute("DELETE FROM users WHERE id=?", (user_id,))


def _get_caller_id(current: dict) -> Optional[int]:
    uid = current.get("user_id") or current.get("id") or current.get("sub")
    try:
        return int(uid) if uid is not None else None
    except (TypeError, ValueError):
        return None


def _check_school_scope(school_id: int, current: dict):
    """Đảm bảo tài khoản thao tác thuộc đúng trường hoặc là Super Admin."""
    if current.get("role") in ("ADMIN", "PLATFORM_ADMIN"):
        return
    if current.get("school_id") != school_id:
        raise HTTPException(403, "Bạn không có quyền truy cập dữ liệu của trường này.")


def _verify_subordinate_access(current: dict, target_user: dict, requested_new_role: Optional[str] = None):
    """
    Ràng buộc phân quyền:
    Hiệu trưởng (HEADMASTER) chỉ được thao tác trên các role cấp dưới: TEACHER, INSPECTOR, PARENT, STUDENT.
    Không được sửa tài khoản Hiệu trưởng khác hoặc Super Admin.
    Không được nâng quyền tài khoản cấp dưới lên Hiệu trưởng hay Admin.
    """
    caller_role = current.get("role")
    if caller_role in ("ADMIN", "PLATFORM_ADMIN"):
        return  # Super Admin có toàn quyền

    target_role = target_user.get("role")
    if target_role not in SUBORDINATE_ROLES:
        raise HTTPException(
            status_code=403,
            detail=(
                f"Hiệu trưởng chỉ có quyền quản lý và chỉnh sửa thông tin các tài khoản thuộc vai trò cấp dưới "
                f"(Giáo viên, Giám thị, Phụ huynh, Học sinh). Tài khoản này có vai trò '{target_role}' vượt thẩm quyền."
            )
        )

    if requested_new_role:
        norm_new_role = requested_new_role.strip().upper()
        if norm_new_role not in SUBORDINATE_ROLES:
            raise HTTPException(
                status_code=403,
                detail=(
                    f"Hiệu trưởng chỉ có thể phân vai trò thuộc cấp dưới: "
                    f"{', '.join(sorted(SUBORDINATE_ROLES))}. Không thể phân vai trò '{norm_new_role}'."
                )
            )


@router.get("")
async def list_school_users(
    school_id: int,
    role: Optional[str] = Query(None, description="Lọc theo vai trò: TEACHER, INSPECTOR, PARENT, STUDENT, HEADMASTER"),
    status: Optional[str] = Query(None, description="Lọc theo trạng thái: ACTIVE, SUSPENDED, PENDING_APPROVAL"),
    q: Optional[str] = Query(None, description="Tìm kiếm họ tên, username, sđt, email, mã định danh"),
    subordinate_only: bool = Query(False, description="Chỉ lấy các tài khoản cấp dưới"),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    current: dict = Depends(require_role("HEADMASTER", "ADMIN", "INSPECTOR"))
):
    """
    Danh sách thành viên trong trường học dành cho Hiệu Trưởng & Ban Quản Trị.
    Cho phép lọc theo vai trò cấp dưới, tìm kiếm thông tin và kiểm tra trạng thái.
    """
    _check_school_scope(school_id, current)
    caller_role = current.get("role")

    conn = get_db()
    try:
        query = """
            SELECT id, school_id, username, email, phone, full_name, dob, gender,
                   avatar_url, role, status, verified_status, verification_method,
                   user_code, student_code, class_name, grade_level,
                   last_login_at, created_at, updated_at
            FROM users
            WHERE school_id=?
        """
        params = [school_id]

        if role:
            query += " AND role=?"
            params.append(role.strip().upper())
        elif subordinate_only:
            query += f" AND role IN ({','.join(['?']*len(SUBORDINATE_ROLES))})"
            params.extend(list(SUBORDINATE_ROLES))

        if status:
            query += " AND status=?"
            params.append(status.strip().upper())

        if q and q.strip():
            kw = f"%{q.strip().lower()}%"
            query += """ AND (
                LOWER(full_name) LIKE ? OR
                LOWER(username) LIKE ? OR
                LOWER(phone) LIKE ? OR
                LOWER(email) LIKE ? OR
                LOWER(COALESCE(user_code,'')) LIKE ? OR
                LOWER(COALESCE(student_code,'')) LIKE ?
            )"""
            params.extend([kw, kw, kw, kw, kw, kw])

        # Đếm tổng số lượng bản ghi
        count_sql = f"SELECT COUNT(*) FROM ({query})"
        total = conn.execute(count_sql, params).fetchone()[0]

        query += " ORDER BY role ASC, id DESC LIMIT ? OFFSET ?"
        offset = (page - 1) * limit
        params.extend([limit, offset])

        rows = conn.execute(query, params).fetchall()

        users_list = []
        for r in rows:
            u = dict(r)
            u_role = u.get("role")
            is_sub = u_role in SUBORDINATE_ROLES
            # Kiểm tra quyền sửa của caller hiện tại
            can_edit = (caller_role in ("ADMIN", "PLATFORM_ADMIN")) or (caller_role == "HEADMASTER" and is_sub)

            users_list.append({
                **u,
                "member_code": u.get("user_code") or u.get("student_code") or f"ID-{u['id']}",
                "is_subordinate": is_sub,
                "can_edit": can_edit,
            })

        return {
            "status": "success",
            "school_id": school_id,
            "total": total,
            "page": page,
            "limit": limit,
            "users": users_list,
        }
    finally:
        conn.close()


@router.get("/unused")
async def list_unused_school_users(
    school_id: int,
    inactive_days: int = Query(90, ge=0, le=3650, description="Số ngày không đăng nhập"),
    never_logged_in_only: bool = Query(False, description="Chỉ lọc tài khoản chưa từng đăng nhập"),
    include_never_logged_in: bool = Query(True, description="Bao gồm tài khoản chưa từng đăng nhập"),
    include_suspended: bool = Query(True, description="Bao gồm tài khoản đang tạm khóa"),
    min_age_days: int = Query(0, ge=0, le=3650, description="Tài khoản tạo tối thiểu N ngày trước"),
    role: Optional[str] = Query(None, description="Lọc theo vai trò cấp dưới"),
    current: dict = Depends(require_role("ADMIN"))
):
    """
    Lọc danh sách các tài khoản cấp dưới không sử dụng (chưa từng đăng nhập,
    lâu ngày không đăng nhập hoặc đang tạm khóa) để Hiệu trưởng/Admin rà soát và xóa.
    """
    _check_school_scope(school_id, current)

    norm_role = None
    if role and role.strip() and role.strip().upper() != "ALL":
        norm_role = role.strip().upper()
        if norm_role not in SUBORDINATE_ROLES:
            raise HTTPException(
                422,
                f"Chỉ hỗ trợ lọc các vai trò cấp dưới: {', '.join(sorted(SUBORDINATE_ROLES))}."
            )

    conn = get_db()
    try:
        caller_id = _get_caller_id(current)
        query = """
            SELECT id, school_id, username, email, phone, full_name,
                   role, status, user_code, student_code, class_name,
                   last_login_at, created_at, updated_at
            FROM users
            WHERE school_id=?
        """
        params = [school_id]
        if caller_id is not None:
            query += " AND id != ?"
            params.append(caller_id)

        if norm_role:
            query += " AND role=?"
            params.append(norm_role)
        else:
            query += f" AND role IN ({','.join(['?'] * len(SUBORDINATE_ROLES))})"
            params.extend(list(SUBORDINATE_ROLES))

        unused_clauses = []
        if never_logged_in_only:
            unused_clauses.append("(last_login_at IS NULL OR TRIM(last_login_at) = '')")
        else:
            if inactive_days > 0:
                unused_clauses.append(
                    "(last_login_at IS NOT NULL AND TRIM(last_login_at) != '' AND datetime(last_login_at) <= datetime('now', 'localtime', ?))"
                )
                params.append(f"-{inactive_days} days")
            if include_never_logged_in:
                unused_clauses.append("(last_login_at IS NULL OR TRIM(last_login_at) = '')")
            if include_suspended:
                unused_clauses.append("status = 'SUSPENDED'")

        if not unused_clauses:
            return {
                "status": "success",
                "school_id": school_id,
                "total": 0,
                "users": [],
            }

        query += f" AND ({' OR '.join(unused_clauses)})"

        if min_age_days > 0:
            query += " AND (created_at IS NULL OR datetime(created_at) <= datetime('now', 'localtime', ?))"
            params.append(f"-{min_age_days} days")

        query += " ORDER BY COALESCE(last_login_at, '') ASC, id DESC"
        rows = conn.execute(query, params).fetchall()

        users_list = []
        for r in rows:
            u = dict(r)
            if not u.get("last_login_at") or not str(u.get("last_login_at")).strip():
                reason = "Chưa từng đăng nhập"
            elif u.get("status") == "SUSPENDED":
                reason = "Đang bị tạm khóa"
            else:
                reason = f"Không đăng nhập trên {inactive_days} ngày"

            users_list.append({
                **u,
                "member_code": u.get("user_code") or u.get("student_code") or f"ID-{u['id']}",
                "unused_reason": reason,
            })

        return {
            "status": "success",
            "school_id": school_id,
            "total": len(users_list),
            "users": users_list,
        }
    finally:
        conn.close()


@router.post("/unused/delete")
async def bulk_delete_unused_users(
    school_id: int,
    req: BulkDeleteUsersRequest,
    current: dict = Depends(require_role("ADMIN"))
):
    """Xóa hàng loạt các tài khoản không sử dụng được chọn."""
    _check_school_scope(school_id, current)

    unique_ids = list(dict.fromkeys(req.user_ids))
    if not unique_ids:
        raise HTTPException(400, "Vui lòng chọn ít nhất một tài khoản để xóa.")

    conn = get_db()
    try:
        caller_id = _get_caller_id(current)
        deleted_ids = []
        skipped = []

        for uid in unique_ids:
            if caller_id is not None and uid == caller_id:
                skipped.append({"id": uid, "reason": "Không thể tự xóa tài khoản đang đăng nhập."})
                continue

            row = conn.execute("SELECT * FROM users WHERE id=? AND school_id=?", (uid, school_id)).fetchone()
            if not row:
                skipped.append({"id": uid, "reason": "Không tìm thấy người dùng trong trường."})
                continue

            target_dict = dict(row)
            try:
                _verify_subordinate_access(current, target_dict)
            except HTTPException as exc:
                skipped.append({"id": uid, "reason": exc.detail})
                continue

            _delete_user_safely(conn, uid)
            deleted_ids.append(uid)

        conn.commit()
        log.info(
            f"[USERS] User #{current.get('id')} đã xóa hàng loạt {len(deleted_ids)} tài khoản không sử dụng tại trường #{school_id}."
        )

        return {
            "status": "success",
            "deleted_count": len(deleted_ids),
            "deleted_ids": deleted_ids,
            "skipped": skipped,
            "message": f"Đã xóa {len(deleted_ids)} tài khoản không sử dụng thành công.",
        }
    finally:
        conn.close()


def _generate_compliant_password() -> str:
    """Sinh mật khẩu ngẫu nhiên >= 8 ký tự có cả chữ và số (ví dụ: Stem@a7K9m2)."""
    alphabet = string.ascii_letters + string.digits
    body = "".join(secrets.choice(alphabet) for _ in range(5))
    digit = secrets.choice(string.digits)
    letter = secrets.choice(string.ascii_letters)
    return f"Stem@{letter}{digit}{body}"


@router.post("/delete-all")
async def delete_all_school_users(
    school_id: int,
    req: DeleteAllUsersRequest,
    current: dict = Depends(require_role("ADMIN"))
):
    """
    Quyền tối cao của ADMIN: Xóa toàn bộ tài khoản trong trường (trừ tài khoản ADMIN / PLATFORM_ADMIN
    và tài khoản đang đăng nhập để không tự khóa quyền quản trị). Giữ nguyên hồ sơ học sinh và lịch sử điểm danh.
    """
    _check_school_scope(school_id, current)
    if not req.confirm:
        raise HTTPException(400, "Vui lòng xác nhận xóa toàn bộ tài khoản (confirm=true).")

    conn = get_db()
    try:
        caller_id = _get_caller_id(current)
        role_filter = (req.role or "").strip().upper()

        query = "SELECT id, username, full_name, role FROM users WHERE school_id=?"
        params: list = [school_id]
        if role_filter and role_filter != "ALL":
            if role_filter in ("ADMIN", "PLATFORM_ADMIN"):
                raise HTTPException(403, "Không thể xóa tài khoản Quản Trị Tối Cao (ADMIN).")
            query += " AND role=?"
            params.append(role_filter)

        rows = conn.execute(query, tuple(params)).fetchall()
        deleted_ids = []
        for r in rows:
            uid = r["id"]
            if r["role"] in ("ADMIN", "PLATFORM_ADMIN"):
                continue
            if caller_id is not None and uid == caller_id:
                continue
            _delete_user_safely(conn, uid)
            deleted_ids.append(uid)

        conn.commit()
        log.warning(
            f"[SECURITY_AUDIT] ADMIN #{caller_id} đã xóa toàn bộ {len(deleted_ids)} tài khoản "
            f"(filter={role_filter or 'ALL'}) tại trường #{school_id}."
        )
        return {
            "status": "success",
            "deleted_count": len(deleted_ids),
            "deleted_ids": deleted_ids,
            "message": f"Đã xóa toàn bộ {len(deleted_ids)} tài khoản thành công (đã bảo vệ tài khoản Admin).",
        }
    finally:
        conn.close()


@router.post("/generate-grade-accounts")
async def generate_grade_accounts(
    school_id: int,
    req: GenerateGradeAccountsRequest,
    current: dict = Depends(require_role("ADMIN", "HEADMASTER"))
):
    """
    Tự động tạo bảng tài khoản theo danh sách học sinh của một khối (mặc định: Khối 10).
    - Nếu học sinh chưa có tài khoản: tự động tạo tài khoản STUDENT và liên kết vào bảng students.
    - Nếu đã có tài khoản: giữ nguyên hoặc đặt lại mật khẩu nếu reset_existing_passwords=true.
    Trả về bảng tài khoản chi tiết (STT, Mã HS, Họ Tên, Lớp, Tên Đăng Nhập, Mật Khẩu, Trạng Thái).
    """
    _check_school_scope(school_id, current)
    if req.grade_level not in (10, 11, 12):
        raise HTTPException(422, "Khối lớp phải là 10, 11 hoặc 12.")

    if req.default_password:
        try:
            validate_password_strength(req.default_password)
        except ValueError as exc:
            raise HTTPException(422, str(exc))

    conn = get_db()
    try:
        sql = """
            SELECT s.id, s.user_id, s.student_code, s.full_name, s.dob, s.gender, s.parent_phone,
                   c.id AS class_id, c.name AS class_name, COALESCE(c.grade_level, ?) AS grade_level
            FROM students s
            JOIN classes c ON s.class_id = c.id
            WHERE s.school_id=? AND s.is_active=1 AND s.is_deleted=0 AND c.is_active=1
              AND (c.grade_level=? OR (c.grade_level IS NULL AND c.name LIKE ?))
        """
        params: list = [req.grade_level, school_id, req.grade_level, f"{req.grade_level}%"]
        if req.class_id:
            sql += " AND c.id=?"
            params.append(req.class_id)
        sql += " ORDER BY c.name ASC, s.student_code ASC, s.full_name ASC"

        students = conn.execute(sql, tuple(params)).fetchall()
        if not students:
            return {
                "status": "success",
                "grade_level": req.grade_level,
                "total_students": 0,
                "created_count": 0,
                "reset_count": 0,
                "existing_count": 0,
                "accounts": [],
                "message": f"Không tìm thấy học sinh khối {req.grade_level} nào trong trường.",
            }

        accounts = []
        created_count = 0
        reset_count = 0
        existing_count = 0

        for idx, stu in enumerate(students, start=1):
            s_code = (stu["student_code"] or f"HS{school_id}-{stu['id']}").strip()
            existing_user = None
            if stu["user_id"]:
                existing_user = conn.execute("SELECT id, username FROM users WHERE id=?", (stu["user_id"],)).fetchone()

            if existing_user:
                if req.reset_existing_passwords:
                    plain_pw = req.default_password or _generate_compliant_password()
                    salt = generate_salt()
                    pw_hash = hash_password(plain_pw, salt)
                    conn.execute(
                        "UPDATE users SET password_hash=?, salt=?, updated_at=datetime('now','localtime') WHERE id=?",
                        (pw_hash, salt, existing_user["id"])
                    )
                    conn.execute(
                        "UPDATE user_refresh_tokens SET revoked_at=datetime('now','localtime') WHERE user_id=? AND revoked_at IS NULL",
                        (existing_user["id"],)
                    )
                    reset_count += 1
                    acc_status = "PASSWORD_RESET"
                else:
                    plain_pw = "(Giữ nguyên mật khẩu hiện tại)"
                    existing_count += 1
                    acc_status = "EXISTING"

                accounts.append({
                    "stt": idx,
                    "student_id": stu["id"],
                    "user_id": existing_user["id"],
                    "student_code": s_code,
                    "full_name": stu["full_name"],
                    "class_name": stu["class_name"],
                    "username": existing_user["username"],
                    "password": plain_pw,
                    "status": acc_status,
                })
                continue

            # Tạo username duy nhất từ student_code
            base_username = re.sub(r"[^a-zA-Z0-9._-]", "", s_code).lower() or f"hs{school_id}_{stu['id']}"
            username = base_username
            suffix = 1
            while conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone():
                username = f"{base_username}_{suffix}"
                suffix += 1

            plain_pw = req.default_password or _generate_compliant_password()
            salt = generate_salt()
            pw_hash = hash_password(plain_pw, salt)

            # SĐT trên tài khoản phải duy nhất trong trường (UNIQUE school_id, phone).
            # SĐT liên lạc là của phụ huynh nên anh chị em có thể trùng -> bỏ trống nếu đã có người dùng.
            acc_phone = (stu["parent_phone"] or "").strip() or None
            if acc_phone and conn.execute(
                "SELECT 1 FROM users WHERE school_id=? AND phone=?", (school_id, acc_phone)
            ).fetchone():
                acc_phone = None

            cur = conn.execute("""
                INSERT INTO users (
                    school_id, username, phone, password_hash, salt,
                    full_name, dob, gender, role, status,
                    verified_status, verification_method, verification_note,
                    user_code, student_code, class_name, grade_level
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'STUDENT', 'ACTIVE',
                          'VERIFIED', 'ADMIN_BATCH_CREATE', ?, ?, ?, ?, ?)
            """, (
                school_id, username, acc_phone, pw_hash, salt,
                stu["full_name"], stu["dob"], stu["gender"],
                f"Tạo tự động theo danh sách khối {req.grade_level}",
                s_code, s_code, stu["class_name"], stu["grade_level"]
            ))
            new_uid = cur.lastrowid
            conn.execute("UPDATE students SET user_id=? WHERE id=?", (new_uid, stu["id"]))
            created_count += 1

            accounts.append({
                "stt": idx,
                "student_id": stu["id"],
                "user_id": new_uid,
                "student_code": s_code,
                "full_name": stu["full_name"],
                "class_name": stu["class_name"],
                "username": username,
                "password": plain_pw,
                "status": "CREATED",
            })

        conn.commit()
        log.info(
            f"[USERS] Tạo bảng tài khoản khối {req.grade_level} tại trường #{school_id}: "
            f"tạo mới {created_count}, đặt lại MK {reset_count}, giữ nguyên {existing_count}."
        )
        return {
            "status": "success",
            "grade_level": req.grade_level,
            "total_students": len(accounts),
            "created_count": created_count,
            "reset_count": reset_count,
            "existing_count": existing_count,
            "accounts": accounts,
            "message": f"Đã xử lý {len(accounts)} học sinh khối {req.grade_level} (tạo mới {created_count}, đặt lại MK {reset_count}).",
        }
    finally:
        conn.close()


@router.delete("/{user_id}")
async def delete_school_user(
    school_id: int,
    user_id: int,
    current: dict = Depends(require_role("ADMIN"))
):
    """Xóa một tài khoản cấp dưới khỏi trường học."""
    _check_school_scope(school_id, current)

    caller_id = _get_caller_id(current)
    if caller_id is not None and user_id == caller_id:
        raise HTTPException(400, "Không thể tự xóa tài khoản của chính mình.")

    conn = get_db()
    try:
        target = conn.execute("SELECT * FROM users WHERE id=? AND school_id=?", (user_id, school_id)).fetchone()
        if not target:
            raise HTTPException(404, "Không tìm thấy người dùng trong trường này.")

        target_dict = dict(target)
        _verify_subordinate_access(current, target_dict)

        _delete_user_safely(conn, user_id)
        conn.commit()

        log.info(
            f"[USERS] User #{current.get('id')} đã xóa tài khoản #{user_id} ({target_dict.get('full_name')}) tại trường #{school_id}."
        )

        return {
            "status": "success",
            "deleted_id": user_id,
            "message": f"Đã xóa tài khoản '{target_dict.get('full_name')}' thành công.",
        }
    finally:
        conn.close()


@router.get("/{user_id}")
async def get_school_user_detail(
    school_id: int,
    user_id: int,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN", "INSPECTOR"))
):
    """Lấy chi tiết hồ sơ thành viên trong trường."""
    _check_school_scope(school_id, current)
    caller_role = current.get("role")

    conn = get_db()
    try:
        row = conn.execute(
            """SELECT id, school_id, username, email, phone, full_name, dob, gender,
                      avatar_url, role, status, verified_status, verification_method,
                      verification_note, verified_at, user_code, student_code,
                      class_name, grade_level, last_login_at, created_at, updated_at
               FROM users WHERE id=? AND school_id=?""",
            (user_id, school_id)
        ).fetchone()

        if not row:
            raise HTTPException(404, "Không tìm thấy người dùng trong trường này.")

        u = dict(row)
        is_sub = u.get("role") in SUBORDINATE_ROLES
        can_edit = (caller_role in ("ADMIN", "PLATFORM_ADMIN")) or (caller_role == "HEADMASTER" and is_sub)

        # Lấy thông tin bổ sung tùy theo role
        extra = {}
        if u.get("role") == "STUDENT":
            stu_row = conn.execute(
                "SELECT id, current_points, parent_phone, parent_name, qr_token FROM students WHERE user_id=? OR (school_id=? AND student_code=?)",
                (user_id, school_id, u.get("student_code") or u.get("user_code"))
            ).fetchone()
            if stu_row:
                extra["student_profile"] = dict(stu_row)

        elif u.get("role") == "PARENT":
            linked_students = conn.execute(
                """SELECT s.id, s.student_code, s.full_name, c.name as class_name, psl.relation_name
                   FROM parent_student_links psl
                   JOIN students s ON psl.student_id = s.id
                   LEFT JOIN classes c ON s.class_id = c.id
                   WHERE psl.parent_user_id=? AND psl.school_id=?""",
                (user_id, school_id)
            ).fetchall()
            extra["linked_children"] = [dict(c) for c in linked_students]

        return {
            "status": "success",
            "user": {
                **u,
                "member_code": u.get("user_code") or u.get("student_code") or f"ID-{u['id']}",
                "is_subordinate": is_sub,
                "can_edit": can_edit,
                **extra,
            }
        }
    finally:
        conn.close()


@router.put("/{user_id}")
async def update_school_user(
    school_id: int,
    user_id: int,
    req: UpdateSchoolUserRequest,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """
    Hiệu trưởng cập nhật chủ động thông tin người dùng cấp dưới:
    - Sửa số điện thoại (phone): Kiểm tra trùng lặp trong trường và tự động đồng bộ sang hồ sơ học sinh/phụ huynh.
    - Sửa email: Kiểm tra định dạng và trùng lặp trong trường.
    - Sửa họ tên, ngày sinh, giới tính, trạng thái hoạt động (ACTIVE/SUSPENDED), vai trò cấp dưới.
    """
    _check_school_scope(school_id, current)

    conn = get_db()
    try:
        target = conn.execute("SELECT * FROM users WHERE id=? AND school_id=?", (user_id, school_id)).fetchone()
        if not target:
            raise HTTPException(404, "Không tìm thấy người dùng cần chỉnh sửa trong trường này.")

        target_dict = dict(target)

        # 1. Kiểm tra thẩm quyền phân quyền cấp dưới
        _verify_subordinate_access(current, target_dict, requested_new_role=req.role)

        updates = []
        params = []

        # 2. Xử lý Họ và tên
        if req.full_name is not None:
            full_name_clean = req.full_name.strip()
            if len(full_name_clean) < 2:
                raise HTTPException(422, "Họ và tên phải có ít nhất 2 ký tự.")
            updates.append("full_name=?")
            params.append(full_name_clean)

        # 3. Xử lý Số điện thoại
        new_phone = None
        if req.phone is not None:
            phone_clean = req.phone.strip()
            if phone_clean:
                # Kiểm tra định dạng số điện thoại
                if not re.match(r"^[0-9+]{9,15}$", phone_clean):
                    raise HTTPException(422, "Số điện thoại không hợp lệ (cần từ 9 đến 15 chữ số).")
                # Kiểm tra tính duy nhất trong trường (ngoại trừ chính tài khoản này)
                dup_phone = conn.execute(
                    "SELECT id, full_name, username FROM users WHERE school_id=? AND phone=? AND id!=?",
                    (school_id, phone_clean, user_id)
                ).fetchone()
                if dup_phone:
                    raise HTTPException(
                        409,
                        f"Số điện thoại '{phone_clean}' đã được đăng ký bởi {dup_phone['full_name']} (@{dup_phone['username']}) trong trường."
                    )
                new_phone = phone_clean
            else:
                new_phone = None  # Xóa số điện thoại

            updates.append("phone=?")
            params.append(new_phone)

        # 4. Xử lý Email
        new_email = None
        if req.email is not None:
            email_clean = req.email.strip().lower()
            if email_clean:
                if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email_clean):
                    raise HTTPException(422, "Định dạng email không hợp lệ.")
                dup_email = conn.execute(
                    "SELECT id, full_name, username FROM users WHERE school_id=? AND LOWER(email)=? AND id!=?",
                    (school_id, email_clean, user_id)
                ).fetchone()
                if dup_email:
                    raise HTTPException(
                        409,
                        f"Email '{email_clean}' đã được sử dụng bởi {dup_email['full_name']} (@{dup_email['username']}) trong trường."
                    )
                new_email = email_clean
            else:
                new_email = None

            updates.append("email=?")
            params.append(new_email)

        # 5. Xử lý Ngày sinh & Giới tính
        if req.dob is not None:
            updates.append("dob=?")
            params.append(req.dob.strip() if req.dob else None)

        if req.gender is not None:
            updates.append("gender=?")
            params.append(req.gender.strip() if req.gender else None)

        # 6. Xử lý Vai trò (Role)
        if req.role is not None:
            new_role_norm = req.role.strip().upper()
            updates.append("role=?")
            params.append(new_role_norm)

        # 7. Xử lý Trạng thái tài khoản (Status)
        if req.status is not None:
            status_norm = req.status.strip().upper()
            if status_norm not in ("ACTIVE", "SUSPENDED", "PENDING_APPROVAL"):
                raise HTTPException(422, "Trạng thái không hợp lệ (chỉ chấp nhận: ACTIVE, SUSPENDED, PENDING_APPROVAL).")
            updates.append("status=?")
            params.append(status_norm)

        # 8. Lớp học & Khối
        if req.class_name is not None:
            updates.append("class_name=?")
            params.append(req.class_name.strip() if req.class_name else None)

        if req.grade_level is not None:
            updates.append("grade_level=?")
            params.append(req.grade_level)

        if not updates:
            return {"status": "success", "message": "Không có trường nào cần cập nhật.", "user": target_dict}

        updates.append("updated_at=datetime('now','localtime')")
        params.append(user_id)

        sql_update = f"UPDATE users SET {', '.join(updates)} WHERE id=?"
        conn.execute(sql_update, params)

        # 9. Tự động đồng bộ dữ liệu liên quan
        target_effective_role = (req.role.strip().upper() if req.role else target_dict.get("role"))

        # a) Nếu là Học sinh: Đồng bộ tên, ngày sinh, giới tính sang bảng `students`
        if target_effective_role == "STUDENT":
            stu_upd = []
            stu_params = []
            if req.full_name is not None:
                stu_upd.append("full_name=?")
                stu_params.append(req.full_name.strip())
            if req.dob is not None:
                stu_upd.append("dob=?")
                stu_params.append(req.dob.strip() if req.dob else None)
            if req.gender is not None:
                stu_upd.append("gender=?")
                stu_params.append(req.gender.strip() if req.gender else None)

            if stu_upd:
                stu_params.extend([user_id, school_id, target_dict.get("student_code") or target_dict.get("user_code") or ""])
                conn.execute(
                    f"UPDATE students SET {', '.join(stu_upd)} WHERE user_id=? OR (school_id=? AND student_code=?)",
                    stu_params
                )

        # b) Nếu là Phụ huynh và có đổi số điện thoại: cập nhật parent_phone liên kết
        elif target_effective_role == "PARENT" and new_phone and target_dict.get("phone"):
            conn.execute(
                "UPDATE students SET parent_phone=? WHERE school_id=? AND parent_phone=?",
                (new_phone, school_id, target_dict["phone"])
            )

        conn.commit()

        # Lấy lại hồ sơ đã cập nhật
        updated_row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        res_user = dict(updated_row)
        res_user.pop("password_hash", None)
        res_user.pop("salt", None)

        log.info(
            f"[USERS] Hiệu trưởng #{current.get('id')} ({current.get('full_name')}) đã sửa thông tin user #{user_id} ({res_user.get('full_name')}) tại trường #{school_id}."
        )

        return {
            "status": "success",
            "message": f"Đã cập nhật thông tin thành viên '{res_user.get('full_name')}' thành công.",
            "user": {
                **res_user,
                "member_code": res_user.get("user_code") or res_user.get("student_code") or f"ID-{res_user['id']}",
            }
        }
    finally:
        conn.close()


@router.post("/{user_id}/reset-password")
async def reset_school_user_password(
    school_id: int,
    user_id: int,
    req: ResetUserPasswordRequest,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """
    Hiệu trưởng chủ động cấp lại hoặc đổi mật khẩu cho tài khoản cấp dưới.
    """
    _check_school_scope(school_id, current)

    # Áp dụng cùng chính sách mật khẩu mạnh như khi đăng ký / đổi mật khẩu (>= 8 ký tự, có chữ và số)
    try:
        validate_password_strength(req.new_password)
    except ValueError as exc:
        raise HTTPException(400, str(exc))

    conn = get_db()
    try:
        target = conn.execute("SELECT * FROM users WHERE id=? AND school_id=?", (user_id, school_id)).fetchone()
        if not target:
            raise HTTPException(404, "Không tìm thấy người dùng trong trường này.")

        target_dict = dict(target)
        _verify_subordinate_access(current, target_dict)

        new_salt = generate_salt()
        new_hash = hash_password(req.new_password, new_salt)

        conn.execute(
            "UPDATE users SET password_hash=?, salt=?, updated_at=datetime('now','localtime') WHERE id=?",
            (new_hash, new_salt, user_id)
        )
        # Thu hồi tất cả refresh token cũ của tài khoản này
        conn.execute("DELETE FROM user_refresh_tokens WHERE user_id=?", (user_id,))
        conn.commit()

        log.info(f"[USERS] Hiệu trưởng #{current.get('id')} đã đặt lại mật khẩu cho user #{user_id}.")

        return {
            "status": "success",
            "message": f"Đã đặt lại mật khẩu cho '{target_dict['full_name']}' thành công."
        }
    finally:
        conn.close()


@router.post("/{user_id}/toggle-status")
async def toggle_school_user_status(
    school_id: int,
    user_id: int,
    req: ToggleUserStatusRequest,
    current: dict = Depends(require_role("HEADMASTER", "ADMIN"))
):
    """
    Khóa hoặc kích hoạt nhanh trạng thái hoạt động của tài khoản cấp dưới.
    """
    _check_school_scope(school_id, current)

    conn = get_db()
    try:
        target = conn.execute("SELECT * FROM users WHERE id=? AND school_id=?", (user_id, school_id)).fetchone()
        if not target:
            raise HTTPException(404, "Không tìm thấy người dùng trong trường này.")

        target_dict = dict(target)
        _verify_subordinate_access(current, target_dict)

        if req.status:
            new_status = req.status.strip().upper()
            if new_status not in ("ACTIVE", "SUSPENDED"):
                raise HTTPException(422, "Trạng thái chỉ có thể là ACTIVE hoặc SUSPENDED.")
        else:
            new_status = "SUSPENDED" if target_dict.get("status") == "ACTIVE" else "ACTIVE"

        conn.execute(
            "UPDATE users SET status=?, updated_at=datetime('now','localtime') WHERE id=?",
            (new_status, user_id)
        )
        if new_status == "SUSPENDED":
            conn.execute("DELETE FROM user_refresh_tokens WHERE user_id=?", (user_id,))
        conn.commit()

        status_text = "kích hoạt" if new_status == "ACTIVE" else "tạm khóa"
        return {
            "status": "success",
            "new_status": new_status,
            "message": f"Đã {status_text} tài khoản '{target_dict['full_name']}'."
        }
    finally:
        conn.close()
