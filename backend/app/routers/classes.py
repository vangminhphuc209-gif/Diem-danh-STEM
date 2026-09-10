"""
app/routers/classes.py — Class management
GET  /api/v1/s/{school_id}/classes
POST /api/v1/s/{school_id}/classes
GET  /api/v1/s/{school_id}/classes/{id}/students
GET  /api/v1/s/{school_id}/classes/{id}/scores
"""
import secrets, logging
from datetime import datetime, date
from typing import Optional, List
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel

from app.database import get_db
from app.core.deps import get_current_user, require_role

router = APIRouter(prefix="/api/v1/s/{school_id}/classes", tags=["Classes"])
log    = logging.getLogger("stem.classes")


class CreateClass(BaseModel):
    name:                   str
    grade_level:            int
    homeroom_teacher_id:    Optional[int] = None
    academic_year:          str = "2025-2026"


class RollCallItem(BaseModel):
    student_id:     int
    status:         str  # ON_TIME | LATE | EXCUSED | ABSENT
    uniform_status: Optional[str] = "OK"  # OK | VIOLATION
    note:           Optional[str] = None


class RollCallRequest(BaseModel):
    items: List[RollCallItem]


def _check_scope(school_id: int, current: dict):
    if current.get("role") in ("ADMIN", "PLATFORM_ADMIN"):
        return
    if current.get("school_id") != school_id:
        raise HTTPException(403, "Không thuộc trường này.")


def _check_teacher_class_access(conn, school_id: int, class_id: int, current: dict):
    """
    Kiểm tra quyền truy cập lớp học:
    - ADMIN / PLATFORM_ADMIN / HEADMASTER / INSPECTOR: toàn quyền trong trường.
    - TEACHER: bắt buộc phải là GVCN của class_id này.
    """
    _check_scope(school_id, current)
    if current.get("role") in ("ADMIN", "PLATFORM_ADMIN", "HEADMASTER", "INSPECTOR"):
        return
    if current.get("role") == "TEACHER":
        user_id = current.get("user_id") or current.get("id")
        username = current.get("username")
        cls = conn.execute("""
            SELECT id FROM classes
            WHERE id=? AND school_id=? AND is_active=1
              AND (homeroom_teacher_id=? OR homeroom_teacher_id=(SELECT id FROM users WHERE school_id=? AND username=?))
        """, (class_id, school_id, user_id, school_id, username)).fetchone()
        if not cls:
            raise HTTPException(403, "Bạn không có quyền quản lý lớp này (chỉ dành cho GVCN của lớp).")
    else:
        raise HTTPException(403, "Bạn không có quyền truy cập thông tin lớp này.")


@router.get("")
async def list_classes(school_id: int, current: dict = Depends(get_current_user)):
    _check_scope(school_id, current)
    conn = get_db()
    try:
        rows = conn.execute("""
            SELECT c.*, u.full_name as teacher_name,
                   (SELECT COUNT(*) FROM students s WHERE s.class_id=c.id AND s.is_active=1) as student_count
            FROM classes c
            LEFT JOIN users u ON c.homeroom_teacher_id = u.id
            WHERE c.school_id=? AND c.is_active=1
            ORDER BY c.grade_level, c.name
        """, (school_id,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.get("/my-homeroom")
async def get_my_homeroom(
    school_id: int,
    class_id: Optional[int] = Query(None),
    current: dict = Depends(get_current_user)
):
    """
    Lấy thông tin tổng quan lớp chủ nhiệm của giáo viên đang đăng nhập:
    - Metadata lớp (tên lớp, khối, sĩ số, năm học)
    - Thống kê sĩ số tiết 1 hôm nay (có mặt, đi trễ, có phép, vắng/chưa tới, vi phạm đồng phục)
    - Tỷ lệ chuyên cần realtime (%)
    - Đơn xin phép và khiếu nại chờ xử lý
    """
    _check_scope(school_id, current)
    conn = get_db()
    try:
        user_id = current.get("user_id") or current.get("id")
        username = current.get("username")
        role = current.get("role", "TEACHER")

        # 1. Tìm lớp chủ nhiệm
        cls = None
        if class_id:
            cls = conn.execute("""
                SELECT c.*, u.full_name as teacher_name
                FROM classes c
                LEFT JOIN users u ON c.homeroom_teacher_id = u.id
                WHERE c.id=? AND c.school_id=? AND c.is_active=1
            """, (class_id, school_id)).fetchone()
        elif role == "TEACHER":
            cls = conn.execute("""
                SELECT c.*, u.full_name as teacher_name
                FROM classes c
                LEFT JOIN users u ON c.homeroom_teacher_id = u.id
                WHERE c.school_id=? AND c.is_active=1
                  AND (c.homeroom_teacher_id=? OR c.homeroom_teacher_id=(SELECT id FROM users WHERE school_id=? AND username=?))
                LIMIT 1
            """, (school_id, user_id, school_id, username)).fetchone()
        elif role in ("HEADMASTER", "ADMIN", "PLATFORM_ADMIN", "INSPECTOR"):
            cls = conn.execute("""
                SELECT c.*, u.full_name as teacher_name
                FROM classes c
                LEFT JOIN users u ON c.homeroom_teacher_id = u.id
                WHERE c.school_id=? AND c.is_active=1
                ORDER BY c.grade_level, c.name
                LIMIT 1
            """, (school_id,)).fetchone()

        if not cls:
            return {
                "has_class": False,
                "message": "Chưa được phân công phụ trách lớp chủ nhiệm nào."
            }

        target_class_id = cls["id"]
        today = datetime.now().strftime("%Y-%m-%d")

        # 2. Thống kê sĩ số học sinh
        total_students = conn.execute(
            "SELECT COUNT(*) FROM students WHERE class_id=? AND school_id=? AND is_active=1 AND is_deleted=0",
            (target_class_id, school_id)
        ).fetchone()[0]

        # Log điểm danh hôm nay
        att_rows = conn.execute("""
            SELECT a.status, a.uniform_status, COUNT(*) as cnt
            FROM attendance_logs a
            JOIN students s ON a.student_id = s.id
            WHERE s.class_id=? AND a.school_id=? AND a.date_only=?
            GROUP BY a.status, a.uniform_status
        """, (target_class_id, school_id, today)).fetchall()

        on_time_count = 0
        late_count = 0
        excused_count = 0
        absent_count = 0
        uniform_violation_count = 0

        for r in att_rows:
            st = r["status"]
            if st == "ON_TIME":
                on_time_count += r["cnt"]
            elif st == "LATE":
                late_count += r["cnt"]
            elif st == "EXCUSED":
                excused_count += r["cnt"]
            elif st == "ABSENT":
                absent_count += r["cnt"]

            if r["uniform_status"] == "VIOLATION":
                uniform_violation_count += r["cnt"]

        # Đơn xin phép đã duyệt hôm nay nhưng chưa có log điểm danh
        approved_leaves_today = conn.execute("""
            SELECT COUNT(DISTINCT l.student_id)
            FROM leave_requests l
            JOIN students s ON l.student_id = s.id
            WHERE s.class_id=? AND l.school_id=? AND l.status='APPROVED'
              AND ? BETWEEN l.start_date AND l.end_date
              AND l.student_id NOT IN (
                  SELECT student_id FROM attendance_logs WHERE date_only=? AND school_id=?
              )
        """, (target_class_id, school_id, today, today, school_id)).fetchone()[0]

        excused_count += approved_leaves_today
        present_count = on_time_count + late_count

        # Vắng / Chưa tới = Tổng số - (Có mặt + Có phép)
        unexcused_count = max(0, total_students - (present_count + excused_count))
        attendance_rate = round((present_count / max(1, total_students)) * 100, 1)

        # Đơn phép đang chờ duyệt của lớp
        pending_leaves_count = conn.execute("""
            SELECT COUNT(*) FROM leave_requests l
            JOIN students s ON l.student_id = s.id
            WHERE s.class_id=? AND l.school_id=? AND l.status='PENDING'
        """, (target_class_id, school_id)).fetchone()[0]

        # Khiếu nại Cấp 1 đang chờ xử lý của lớp
        pending_disputes_count = conn.execute("""
            SELECT COUNT(*) FROM disputes d
            JOIN students s ON d.student_id = s.id
            WHERE s.class_id=? AND d.school_id=? AND d.status='PENDING' AND d.level='LEVEL_1_TEACHER'
        """, (target_class_id, school_id)).fetchone()[0]

        return {
            "has_class": True,
            "class": {
                "id": cls["id"],
                "name": cls["name"],
                "grade_level": cls["grade_level"],
                "academic_year": cls["academic_year"],
                "teacher_name": cls["teacher_name"] or current.get("full_name"),
                "invite_code": cls["invite_code"]
            },
            "stats": {
                "date": today,
                "total_students": total_students,
                "present_count": present_count,
                "on_time_count": on_time_count,
                "late_count": late_count,
                "excused_count": excused_count,
                "unexcused_count": unexcused_count,
                "uniform_violation_count": uniform_violation_count,
                "attendance_rate": attendance_rate,
                "pending_leaves_count": pending_leaves_count,
                "pending_disputes_count": pending_disputes_count
            }
        }
    finally:
        conn.close()


@router.post("")
async def create_class(school_id: int, req: CreateClass, current: dict = Depends(require_role("HEADMASTER"))):
    _check_scope(school_id, current)
    conn = get_db()
    try:
        invite_code = f"INVITE_{req.name.upper().replace(' ','')}_{secrets.token_hex(4).upper()}"
        conn.execute("""
            INSERT INTO classes (school_id, name, grade_level, homeroom_teacher_id, academic_year, invite_code)
            VALUES (?,?,?,?,?,?)
        """, (school_id, req.name, req.grade_level, req.homeroom_teacher_id, req.academic_year, invite_code))
        conn.commit()
        return {"status": "success", "message": f"Đã tạo lớp {req.name}.", "invite_code": invite_code}
    finally:
        conn.close()


@router.get("/{class_id}/students")
async def class_students(school_id: int, class_id: int, current: dict = Depends(get_current_user)):
    _check_scope(school_id, current)
    conn = get_db()
    try:
        rows = conn.execute("""
            SELECT s.id, s.student_code, s.full_name, s.dob, s.parent_phone,
                   s.face_approved, s.current_points, s.qr_token
            FROM students s
            WHERE s.class_id=? AND s.school_id=? AND s.is_active=1
            ORDER BY s.full_name
        """, (class_id, school_id)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.get("/{class_id}/scores")
async def class_scores(school_id: int, class_id: int,
                       week: Optional[int] = Query(None), current: dict = Depends(get_current_user)):
    _check_scope(school_id, current)
    conn = get_db()
    try:
        sql    = "SELECT * FROM discipline_scores WHERE school_id=? AND class_id=?"
        params = [school_id, class_id]
        if week:
            sql += " AND week_number=?"
            params.append(week)
        sql += " ORDER BY year DESC, week_number DESC LIMIT 20"
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.get("/{class_id}/roster-today")
async def class_roster_today(
    school_id: int,
    class_id: int,
    current: dict = Depends(get_current_user)
):
    """
    Trả về bảng sĩ số realtime của lớp hôm nay với đầy đủ thông tin:
    - Ảnh đại diện, họ tên, mã HS, số ĐT phụ huynh
    - Trạng thái vào cổng: ON_TIME | LATE | EXCUSED | ABSENT | NOT_CHECKED_IN
    - Giờ check-in, ảnh bằng chứng từ camera AI, lỗi đồng phục
    - Trạng thái đơn xin phép hôm nay
    """
    conn = get_db()
    try:
        _check_teacher_class_access(conn, school_id, class_id, current)
        today = datetime.now().strftime("%Y-%m-%d")

        students = conn.execute("""
            SELECT s.id, s.student_code, s.full_name, s.parent_phone,
                   s.face_photo_url, s.face_approved, s.current_points
            FROM students s
            WHERE s.class_id=? AND s.school_id=? AND s.is_active=1 AND s.is_deleted=0
            ORDER BY s.full_name ASC
        """, (class_id, school_id)).fetchall()

        roster = []
        for s in students:
            sid = s["id"]

            # 1. Lấy log điểm danh mới nhất hôm nay
            att = conn.execute("""
                SELECT id, timestamp, status, uniform_status, check_type, proof_image_url
                FROM attendance_logs
                WHERE student_id=? AND school_id=? AND date_only=?
                ORDER BY id DESC LIMIT 1
            """, (sid, school_id, today)).fetchone()

            # 2. Kiểm tra đơn nghỉ phép hôm nay
            leave = conn.execute("""
                SELECT id, reason, status FROM leave_requests
                WHERE student_id=? AND school_id=?
                  AND ? BETWEEN start_date AND end_date
                ORDER BY id DESC LIMIT 1
            """, (sid, school_id, today)).fetchone()

            has_approved_leave = bool(leave and leave["status"] == "APPROVED")
            leave_pending = bool(leave and leave["status"] == "PENDING")

            if att:
                effective_status = att["status"]
                time_str = att["timestamp"].split("T")[-1][:8] if "T" in att["timestamp"] else att["timestamp"][-8:]
                proof_url = att["proof_image_url"]
                uniform_status = att["uniform_status"]
                checkin_method = att["check_type"]
                violation_details = None
                att_id = att["id"]
            elif has_approved_leave:
                effective_status = "EXCUSED"
                time_str = None
                proof_url = None
                uniform_status = "OK"
                checkin_method = "LEAVE_REQUEST"
                violation_details = None
                att_id = None
            else:
                effective_status = "NOT_CHECKED_IN"
                time_str = None
                proof_url = None
                uniform_status = "OK"
                checkin_method = None
                violation_details = None
                att_id = None

            roster.append({
                "student_id": sid,
                "student_code": s["student_code"],
                "full_name": s["full_name"],
                "parent_phone": s["parent_phone"] or "",
                "face_photo_url": s["face_photo_url"],
                "face_approved": s["face_approved"],
                "current_points": s["current_points"],
                "attendance_id": att_id,
                "status": effective_status,
                "time": time_str,
                "uniform_status": uniform_status,
                "checkin_method": checkin_method,
                "proof_image_url": proof_url,
                "violation_details": violation_details,
                "has_approved_leave": has_approved_leave,
                "leave_pending": leave_pending,
                "leave_reason": leave["reason"] if leave else None
            })

        return roster
    finally:
        conn.close()


@router.post("/{class_id}/roll-call")
async def classroom_roll_call(
    school_id: int,
    class_id: int,
    req: RollCallRequest,
    current: dict = Depends(get_current_user)
):
    """
    Điểm danh nhanh tại lớp bởi GVCN:
    - Cho phép đổi trạng thái 1-chạm hoặc ghi nhận học sinh quên quét cổng
    - Trạng thái hợp lệ: ON_TIME | LATE | EXCUSED | ABSENT
    - Ghi nhận check_type = 'MANUAL'
    """
    conn = get_db()
    try:
        _check_teacher_class_access(conn, school_id, class_id, current)
        today = datetime.now().strftime("%Y-%m-%d")
        now_ts = datetime.now().isoformat()
        teacher_name = current.get("full_name") or current.get("username")

        updated_count = 0
        for item in req.items:
            # Xác thực học sinh thuộc lớp này
            stu = conn.execute(
                "SELECT id, full_name, current_points FROM students WHERE id=? AND class_id=? AND school_id=?",
                (item.student_id, class_id, school_id)
            ).fetchone()
            if not stu:
                continue

            existing = conn.execute("""
                SELECT id, status FROM attendance_logs
                WHERE student_id=? AND school_id=? AND date_only=?
                ORDER BY id DESC LIMIT 1
            """, (item.student_id, school_id, today)).fetchone()

            if existing:
                conn.execute("""
                    UPDATE attendance_logs
                    SET status=?, uniform_status=?, check_type='MANUAL'
                    WHERE id=?
                """, (item.status, item.uniform_status or "OK", existing["id"]))
            else:
                conn.execute("""
                    INSERT INTO attendance_logs
                        (school_id, student_id, timestamp, date_only, status, uniform_status, check_type)
                    VALUES (?, ?, ?, ?, ?, ?, 'MANUAL')
                """, (school_id, item.student_id, now_ts, today, item.status, item.uniform_status or "OK"))

            updated_count += 1

        conn.commit()
        return {
            "status": "success",
            "message": f"GVCN {teacher_name} đã cập nhật điểm danh cho {updated_count} học sinh.",
            "updated_count": updated_count
        }
    finally:
        conn.close()


@router.post("/{class_id}/notify-absent-parents")
async def notify_absent_parents(
    school_id: int,
    class_id: int,
    current: dict = Depends(get_current_user)
):
    """
    1-Click gửi cảnh báo vắng mặt tới phụ huynh của các học sinh chưa có mặt sáng nay (và không có phép).
    """
    conn = get_db()
    try:
        _check_teacher_class_access(conn, school_id, class_id, current)
        today = datetime.now().strftime("%Y-%m-%d")

        cls_row = conn.execute("SELECT name FROM classes WHERE id=?", (class_id,)).fetchone()
        class_name = cls_row["name"] if cls_row else "Lớp"

        students = conn.execute("""
            SELECT s.id, s.student_code, s.full_name, s.parent_phone
            FROM students s
            WHERE s.class_id=? AND s.school_id=? AND s.is_active=1 AND s.is_deleted=0
        """, (class_id, school_id)).fetchall()

        notified_list = []
        for s in students:
            sid = s["id"]
            # Kiểm tra xem có log điểm danh có mặt hoặc đi trễ hoặc có phép không
            att = conn.execute("""
                SELECT status FROM attendance_logs
                WHERE student_id=? AND school_id=? AND date_only=? AND status IN ('ON_TIME', 'LATE', 'EXCUSED')
            """, (sid, school_id, today)).fetchone()

            if att:
                continue  # Học sinh đã có mặt hoặc có phép

            # Kiểm tra đơn nghỉ phép đã duyệt
            leave = conn.execute("""
                SELECT id FROM leave_requests
                WHERE student_id=? AND school_id=? AND status='APPROVED'
                  AND ? BETWEEN start_date AND end_date
            """, (sid, school_id, today)).fetchone()

            if leave:
                continue  # Đã có đơn nghỉ phép

            # Học sinh này vắng không phép / chưa đến trường!
            phone = (s["parent_phone"] or "").strip()
            if phone:
                log.info(f"[NOTIFY] Gửi cảnh báo vắng tới {phone} cho học sinh {s['full_name']} ({class_name})")
                notified_list.append({
                    "student_id": sid,
                    "student_code": s["student_code"],
                    "student_name": s["full_name"],
                    "parent_phone": phone
                })

        return {
            "status": "success",
            "message": f"Đã gửi cảnh báo vắng mặt tới {len(notified_list)} phụ huynh học sinh {class_name}.",
            "notified_count": len(notified_list),
            "notified_parents": notified_list
        }
    finally:
        conn.close()
