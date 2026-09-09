"""
app/routers/attendance.py — Attendance logs
GET  /api/v1/s/{school_id}/attendance          — List logs (TEACHER/INSPECTOR/HEADMASTER)
GET  /api/v1/s/{school_id}/attendance/today    — Today summary
POST /api/v1/s/{school_id}/attendance/sync     — Camera station push (edge sync)
GET  /api/v1/s/{school_id}/attendance/student/{student_id} — Student's own history
"""
import logging
import json
from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends, Query, Header, BackgroundTasks, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.config import UPLOAD_DIR
from app.core.deps import get_current_user, require_role
from app.services.notification_service import notify_parent_attendance
from app.core.rate_limit import check_rate_limit, get_client_ip
from app.routers.websocket import broadcast_to_school

router = APIRouter(prefix="/api/v1/s/{school_id}/attendance", tags=["Attendance"])
log    = logging.getLogger("stem.attendance")



class AttendanceSync(BaseModel):
    """Payload sent by Raspberry Pi / edge camera station."""
    station_secret_key: str
    student_qr_token:   Optional[str] = None
    student_code:       Optional[str] = None
    timestamp:          str                   # ISO datetime
    check_type:         str = "FACE_AI"       # FACE_AI | QR_SCAN | MANUAL
    status:             str = "ON_TIME"       # ON_TIME | LATE | ABSENT
    uniform_status:     str = "UNKNOWN"
    spoof_status:       str = "SKIPPED"
    confidence_score:   float = 0.0
    proof_image_url:    Optional[str] = None


def _check_scope(school_id: int, current: dict):
    if current.get("role") in ("ADMIN", "PLATFORM_ADMIN"):
        return
    if current.get("school_id") != school_id:
        raise HTTPException(403, "Không thuộc trường này.")


@router.get("")
async def list_attendance(
    school_id: int,
    date:      Optional[str] = Query(None, description="YYYY-MM-DD"),
    class_id:  Optional[int] = Query(None),
    student_id: Optional[int] = Query(None),
    current:   dict = Depends(require_role("TEACHER", "INSPECTOR", "HEADMASTER"))
):
    _check_scope(school_id, current)
    conn = get_db()
    try:
        sql = """
            SELECT a.*, s.full_name, s.student_code, c.name as class_name
            FROM attendance_logs a
            JOIN students s ON a.student_id = s.id
            LEFT JOIN classes c ON s.class_id = c.id
            WHERE a.school_id=?
        """
        params = [school_id]
        if date:
            sql += " AND a.date_only=?"
            params.append(date)
        if class_id:
            sql += " AND s.class_id=?"
            params.append(class_id)
        if student_id:
            sql += " AND a.student_id=?"
            params.append(student_id)
        # TEACHER scope: only own class
        if current["role"] == "TEACHER":
            sql += " AND c.homeroom_teacher_id=(SELECT id FROM users WHERE school_id=? AND username=?)"
            params += [school_id, current["username"]]
        sql += " ORDER BY a.timestamp DESC LIMIT 500"
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.get("/today")
async def today_summary(
    school_id: int,
    current:   dict = Depends(require_role("TEACHER", "INSPECTOR", "HEADMASTER"))
):
    _check_scope(school_id, current)
    conn = get_db()
    try:
        today = datetime.now().strftime("%Y-%m-%d")
        rows  = conn.execute("""
            SELECT a.status, COUNT(*) as cnt
            FROM attendance_logs a
            WHERE a.school_id=? AND a.date_only=?
            GROUP BY a.status
        """, (school_id, today)).fetchall()
        result = {"date": today, "ON_TIME": 0, "LATE": 0, "ABSENT": 0, "EXCUSED": 0}
        for r in rows:
            if r["status"] in result:
                result[r["status"]] = r["cnt"]

        # Tổng số học sinh đang hoạt động
        total_active = conn.execute(
            "SELECT COUNT(*) FROM students WHERE school_id=? AND is_active=1 AND is_deleted=0",
            (school_id,)
        ).fetchone()[0]

        recorded_students = sum(v for k, v in result.items() if k not in ("date", "ABSENT"))
        if result["ABSENT"] == 0 and total_active > recorded_students:
            result["ABSENT"] = total_active - recorded_students

        result["total"] = total_active if total_active > 0 else recorded_students
        result["present"] = result["ON_TIME"] + result["LATE"]
        return result
    finally:
        conn.close()


@router.post("/sync")
async def edge_sync(school_id: int, req: AttendanceSync, background_tasks: BackgroundTasks, request: Request):
    """
    Called by Raspberry Pi camera stations. No JWT required — authenticated by station secret key.
    """
    check_rate_limit(f"sync:{get_client_ip(request)}", max_calls=200, window_seconds=60)
    conn = get_db()
    try:
        # Authenticate station
        station = conn.execute(
            "SELECT * FROM camera_stations WHERE school_id=? AND secret_key=?",
            (school_id, req.station_secret_key)
        ).fetchone()
        if not station:
            raise HTTPException(403, "Secret key trạm camera không hợp lệ.")

        # Update station last ping
        conn.execute(
            "UPDATE camera_stations SET status='ONLINE', last_ping_at=datetime('now','localtime') WHERE id=?",
            (station["id"],)
        )

        # Find student
        student = None
        if req.student_qr_token:
            student = conn.execute("SELECT * FROM students WHERE school_id=? AND qr_token=?", (school_id, req.student_qr_token)).fetchone()
        elif req.student_code:
            student = conn.execute("SELECT * FROM students WHERE school_id=? AND student_code=?", (school_id, req.student_code)).fetchone()

        if not student:
            conn.commit()
            return {"status": "not_found", "message": "Không nhận diện được học sinh."}

        # Parse date & time
        try:
            dt = datetime.fromisoformat(req.timestamp)
        except Exception:
            dt = datetime.now()
        date_only = dt.strftime("%Y-%m-%d")
        time_only = dt.strftime("%H:%M")

        # Load school rules config — hỗ trợ cả cấu trúc phẳng và cấu trúc lồng AI (H-5)
        school_row = conn.execute("SELECT rules_config FROM schools WHERE id=?", (school_id,)).fetchone()
        rules = json.loads(school_row["rules_config"] or "{}") if school_row else {}
        time_rules = rules.get("time_rules") if isinstance(rules.get("time_rules"), dict) else {}
        uniform_rules = rules.get("uniform_rules") if isinstance(rules.get("uniform_rules"), dict) else {}

        checkin_from = rules.get("checkin_from") or time_rules.get("gate_open", "05:00")
        checkin_late_until = rules.get("checkin_late_until") or time_rules.get("late_cutoff", "19:00")
        checkin_on_time_until = rules.get("checkin_on_time_until") or time_rules.get("on_time_deadline", "07:15")

        # Validate gate hours — reject out of operational bounds
        if time_only < checkin_from or time_only > checkin_late_until:
            conn.commit()
            return {
                "status": "out_of_hours",
                "message": f"Ngoài khung giờ điểm danh trường học ({checkin_from} - {checkin_late_until})."
            }

        # Auto-enforce LATE status if checked in after checkin_on_time_until
        effective_status = req.status
        if effective_status == "ON_TIME" and time_only > checkin_on_time_until:
            effective_status = "LATE"

        # Prevent duplicate for same day
        dup = conn.execute(
            "SELECT id FROM attendance_logs WHERE student_id=? AND date_only=? AND check_type=?",
            (student["id"], date_only, req.check_type)
        ).fetchone()
        if dup:
            conn.commit()
            return {"status": "duplicate", "message": "Học sinh đã điểm danh hôm nay."}

        conn.execute("""
            INSERT INTO attendance_logs (
                student_id, camera_station_id, school_id,
                timestamp, date_only, check_type, status,
                uniform_status, spoof_status, confidence_score, proof_image_url
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, (
            student["id"], station["id"], school_id,
            req.timestamp, date_only, req.check_type, effective_status,
            req.uniform_status, req.spoof_status, req.confidence_score, req.proof_image_url
        ))

        # Trừ điểm kỷ luật độc lập cho cả đi trễ và vi phạm trang phục
        deduct = 0
        if effective_status == "LATE":
            deduct += rules.get("late_deduct_points") or time_rules.get("late_deduct_points", 2)
        if req.uniform_status == "VIOLATION":
            u_deduct = rules.get("violation_deduct_points") or uniform_rules.get("shirt", {}).get("violation_deduct_points", 3)
            deduct += u_deduct

        if deduct:
            conn.execute("UPDATE students SET current_points = MAX(0, current_points - ?) WHERE id=?", (deduct, student["id"]))

        conn.commit()

        # Lấy tên lớp học của học sinh để hiển thị thông báo đầy đủ
        class_name = ""
        if student["class_id"]:
            c_row = conn.execute("SELECT name FROM classes WHERE id=?", (student["class_id"],)).fetchone()
            if c_row:
                class_name = c_row["name"]

        # ── Broadcast realtime lên WebSocket dashboard ──
        ws_payload = {
            "type":           "ATTENDANCE_LOG",
            "school_id":      school_id,
            "student_id":     student["id"],
            "student_name":   student["full_name"],
            "student_code":   student["student_code"],
            "class_name":     class_name,
            "status":         effective_status,
            "check_type":     req.check_type,
            "uniform_status": req.uniform_status,
            "confidence":     req.confidence_score,
            "timestamp":      req.timestamp,
            "station_id":     station["id"],
            "station_name":   dict(station).get("name", ""),
            "points_deducted": deduct,
        }
        background_tasks.add_task(broadcast_to_school, school_id, ws_payload)
        log.info(f"[WS] Broadcast attendance to school {school_id}: {student['full_name']} → {effective_status}")

        # Gửi thông báo đến phụ huynh nếu có SĐT phụ huynh
        if student["parent_phone"]:
            background_tasks.add_task(
                notify_parent_attendance,
                school_id,
                student["full_name"],
                student["parent_phone"],
                time_only,
                effective_status
            )

        return {
            "status":          "success",
            "message":         f"Điểm danh thành công: {student['full_name']}",
            "student_name":    student["full_name"],
            "check_status":    effective_status,
            "points_deducted": deduct
        }
    finally:
        conn.close()



@router.get("/student/{student_id}")
async def student_attendance(school_id: int, student_id: int, current: dict = Depends(get_current_user)):
    _check_scope(school_id, current)
    conn = get_db()
    try:
        # Student can only see own records
        if current["role"] == "STUDENT":
            me = conn.execute("SELECT id FROM students WHERE user_id=? AND school_id=?", (current["user_id"], school_id)).fetchone()
            if not me or me["id"] != student_id:
                raise HTTPException(403, "Bạn chỉ có thể xem lịch sử của mình.")
        elif current["role"] == "PARENT":
            link = conn.execute(
                "SELECT id FROM parent_student_links WHERE parent_user_id=? AND student_id=? AND school_id=?",
                (current["user_id"], student_id, school_id)
            ).fetchone()
            if not link:
                # Fallback đối chiếu SĐT
                stu = conn.execute("""
                    SELECT id FROM students
                    WHERE id=? AND school_id=? AND parent_phone=(SELECT phone FROM users WHERE id=?)
                """, (student_id, school_id, current["user_id"])).fetchone()
                if not stu:
                    raise HTTPException(403, "Bạn chỉ có thể xem lịch sử điểm danh của con mình.")

        rows = conn.execute("""
            SELECT * FROM attendance_logs WHERE student_id=? AND school_id=?
            ORDER BY timestamp DESC LIMIT 60
        """, (student_id, school_id)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.post("/mark-absent-today")
async def mark_absent_today(
    school_id: int,
    current: dict = Depends(require_role("TEACHER", "INSPECTOR", "HEADMASTER", "ADMIN"))
):
    """
    Quét danh sách toàn trường sau giờ đóng cổng:
    - Nếu học sinh có đơn nghỉ phép APPROVED hợp lệ hôm nay -> Đánh dấu EXCUSED.
    - Nếu học sinh không có đơn nghỉ phép -> Đánh dấu ABSENT và trừ điểm chuyên cần.
    """
    _check_scope(school_id, current)
    conn = get_db()
    try:
        today = datetime.now().strftime("%Y-%m-%d")
        
        # Tìm các học sinh hoạt động chưa có bản ghi điểm danh hôm nay
        unrecorded = conn.execute("""
            SELECT s.id, s.full_name, s.current_points
            FROM students s
            WHERE s.school_id=? AND s.is_active=1 AND s.is_deleted=0
              AND s.id NOT IN (
                  SELECT student_id FROM attendance_logs WHERE school_id=? AND date_only=?
              )
        """, (school_id, school_id, today)).fetchall()

        marked_absent = 0
        marked_excused = 0

        # Lấy quy định trừ điểm vắng
        school_row = conn.execute("SELECT rules_config FROM schools WHERE id=?", (school_id,)).fetchone()
        rules = json.loads(school_row["rules_config"] or "{}") if school_row else {}
        time_rules = rules.get("time_rules") if isinstance(rules.get("time_rules"), dict) else {}
        absent_deduct = rules.get("absent_deduct_points") or time_rules.get("absent_deduct_points", 5)

        for stu in unrecorded:
            # Kiểm tra đơn nghỉ phép đã duyệt
            leave = conn.execute("""
                SELECT id FROM leave_requests
                WHERE student_id=? AND school_id=? AND status IN ('APPROVE', 'APPROVED') AND ? BETWEEN start_date AND end_date
            """, (stu["id"], school_id, today)).fetchone()

            if leave:
                status_val = "EXCUSED"
                marked_excused += 1
                deduct = 0
            else:
                status_val = "ABSENT"
                marked_absent += 1
                deduct = absent_deduct

            conn.execute("""
                INSERT INTO attendance_logs (
                    student_id, school_id, timestamp, date_only, check_type, status,
                    uniform_status, spoof_status, confidence_score
                ) VALUES (?, ?, datetime('now','localtime'), ?, 'MANUAL', ?, 'UNKNOWN', 'SKIPPED', 1.0)
            """, (stu["id"], school_id, today, status_val))

            if deduct > 0:
                conn.execute("UPDATE students SET current_points = MAX(0, current_points - ?) WHERE id=?", (deduct, stu["id"]))

        conn.commit()
        return {
            "status": "success",
            "message": f"Chốt chuyên cần hôm nay thành công: {marked_absent} vắng không phép, {marked_excused} nghỉ có phép.",
            "marked_absent": marked_absent,
            "marked_excused": marked_excused,
            "total_processed": len(unrecorded)
        }
    finally:
        conn.close()


@router.get("/export-csv")
async def export_attendance_csv(
    school_id: int,
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    date: Optional[str] = Query(None),
    current: dict = Depends(require_role("TEACHER", "INSPECTOR", "HEADMASTER", "ADMIN"))
):
    """Xuất báo cáo chuyên cần CSV phục vụ thống kê & tải về."""
    _check_scope(school_id, current)
    if date and not date_from and not date_to:
        date_from = date
        date_to = date
    from app.services.report_service import generate_attendance_csv
    csv_rel = await generate_attendance_csv(school_id, date_from, date_to)
    filename = csv_rel.split("/")[-1]
    filepath = UPLOAD_DIR / "reports" / filename
    return FileResponse(
        path=str(filepath),
        media_type="text/csv; charset=utf-8",
        filename=filename,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )

