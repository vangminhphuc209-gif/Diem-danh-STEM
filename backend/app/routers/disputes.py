"""
app/routers/disputes.py — 2-level dispute system
POST /api/v1/s/{school_id}/disputes              — Create dispute (STUDENT/PARENT)
GET  /api/v1/s/{school_id}/disputes              — List disputes (TEACHER/INSPECTOR)
PUT  /api/v1/s/{school_id}/disputes/{id}/resolve — Resolve or escalate (TEACHER→INSPECTOR)
"""
import logging
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.core.deps import get_current_user, require_role

router = APIRouter(prefix="/api/v1/s/{school_id}/disputes", tags=["Disputes"])
log    = logging.getLogger("stem.disputes")


class CreateDispute(BaseModel):
    attendance_log_id: Optional[int] = None
    student_id:        int
    reason:            str
    proof_image_url:   Optional[str] = None


class ResolveDispute(BaseModel):
    action:          str           # APPROVE | REJECT | ESCALATE
    resolution_note: Optional[str] = None


def _check_scope(school_id: int, current: dict):
    if current["school_id"] != school_id:
        raise HTTPException(403, "Không thuộc trường này.")


@router.post("")
async def create_dispute(school_id: int, req: CreateDispute, current: dict = Depends(get_current_user)):
    _check_scope(school_id, current)
    conn = get_db()
    try:
        # Mark attendance log as disputed
        if req.attendance_log_id:
            conn.execute("UPDATE attendance_logs SET is_disputed=1 WHERE id=? AND school_id=?",
                         (req.attendance_log_id, school_id))
        conn.execute("""
            INSERT INTO disputes (attendance_log_id, student_id, school_id, reason, proof_image_url, level, status)
            VALUES (?,?,?,?,?,'LEVEL_1_TEACHER','PENDING')
        """, (req.attendance_log_id, req.student_id, school_id, req.reason, req.proof_image_url))
        conn.commit()
        return {"status": "success", "message": "Đã gửi khiếu nại đến GVCN. Thời gian xử lý: 24-48 giờ."}
    finally:
        conn.close()


@router.get("")
async def list_disputes(
    school_id: int,
    status:    Optional[str] = Query(None),
    level:     Optional[str] = Query(None),
    current:   dict = Depends(require_role("TEACHER", "INSPECTOR", "HEADMASTER"))
):
    _check_scope(school_id, current)
    conn = get_db()
    try:
        sql    = """
            SELECT d.*, s.full_name as student_name, s.student_code, c.name as class_name
            FROM disputes d
            JOIN students s ON d.student_id = s.id
            LEFT JOIN classes c ON s.class_id = c.id
            WHERE d.school_id=?
        """
        params = [school_id]
        if status:
            sql += " AND d.status=?"
            params.append(status)
        if level:
            sql += " AND d.level=?"
            params.append(level)
        # TEACHER: only their class's disputes at level 1
        if current["role"] == "TEACHER":
            sql += " AND d.level='LEVEL_1_TEACHER' AND c.homeroom_teacher_id=(SELECT id FROM users WHERE school_id=? AND username=?)"
            params += [school_id, current["username"]]
        # INSPECTOR: sees all level 2
        elif current["role"] == "INSPECTOR":
            sql += " AND d.level='LEVEL_2_INSPECTOR'"
        sql += " ORDER BY d.created_at DESC LIMIT 200"
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.put("/{dispute_id}/resolve")
async def resolve_dispute(
    school_id: int, dispute_id: int, req: ResolveDispute,
    current: dict = Depends(require_role("TEACHER", "INSPECTOR", "HEADMASTER"))
):
    _check_scope(school_id, current)
    if req.action not in ("APPROVE", "REJECT", "ESCALATE"):
        raise HTTPException(422, "action phải là APPROVE, REJECT hoặc ESCALATE.")
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM disputes WHERE id=? AND school_id=?", (dispute_id, school_id)).fetchone()
        if not row:
            raise HTTPException(404, "Không tìm thấy khiếu nại.")
        if row["status"] not in ("PENDING", "ESCALATED"):
            raise HTTPException(409, f"Khiếu nại đã được xử lý: {row['status']}.")

        new_status = req.action if req.action != "ESCALATE" else "ESCALATED"
        new_level  = row["level"]
        if req.action == "ESCALATE":
            new_level = "LEVEL_2_INSPECTOR"

        conn.execute("""
            UPDATE disputes SET status=?, level=?, resolver_id=?, resolution_note=?,
                                updated_at=datetime('now','localtime')
            WHERE id=?
        """, (new_status, new_level, current["user_id"], req.resolution_note, dispute_id))

        # If approved: restore attendance point deduction
        if req.action == "APPROVE" and row["attendance_log_id"]:
            conn.execute("UPDATE attendance_logs SET status='EXCUSED', is_disputed=0 WHERE id=?", (row["attendance_log_id"],))

        conn.commit()
        msg = {"APPROVE": "Đã chấp nhận khiếu nại.", "REJECT": "Đã từ chối khiếu nại.", "ESCALATE": "Đã chuyển lên Giám Thị Cấp 2."}[req.action]
        return {"status": "success", "message": msg}
    finally:
        conn.close()
