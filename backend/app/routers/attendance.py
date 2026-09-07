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
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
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
    if current["school_id"] != school_id:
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
            result[r["status"]] = r["cnt"]
        result["total"] = sum(v for k, v in result.items() if k not in ("date",))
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

        # Load school rules config (H-5)
        school_row = conn.execute("SELECT rules_config FROM schools WHERE id=?", (school_id,)).fetchone()
        rules = json.loads(school_row["rules_config"] or "{}") if school_row else {}

        checkin_from = rules.get("checkin_from", "05:00")
        checkin_late_until = rules.get("checkin_late_until", "19:00")
        checkin_on_time_until = rules.get("checkin_on_time_until", "07:15")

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

        # Deduct points for violations
        deduct = 0
        if effective_status == "LATE":
            deduct = rules.get("late_deduct_points", 2)
        elif req.uniform_status == "VIOLATION":
            deduct += rules.get("violation_deduct_points", 3)
        if deduct:
            conn.execute("UPDATE students SET current_points = MAX(0, current_points - ?) WHERE id=?", (deduct, student["id"]))

        conn.commit()

        # ── Broadcast realtime lên WebSocket dashboard ──
        ws_payload = {
            "type":           "ATTENDANCE_LOG",
            "school_id":      school_id,
            "student_id":     student["id"],
            "student_name":   student["full_name"],
            "student_code":   student["student_code"],
            "status":         effective_status,
            "check_type":     req.check_type,
            "uniform_status": req.uniform_status,
            "confidence":     req.confidence_score,
            "timestamp":      req.timestamp,
            "station_id":     station["id"],
            "station_name":   station.get("name", ""),
            "points_deducted": deduct,
        }
        background_tasks.add_task(broadcast_to_school, school_id, ws_payload)
        log.info(f"[WS] Broadcast attendance to school {school_id}: {student['full_name']} → {effective_status}")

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
        rows = conn.execute("""
            SELECT * FROM attendance_logs WHERE student_id=? AND school_id=?
            ORDER BY timestamp DESC LIMIT 60
        """, (student_id, school_id)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
