"""
app/routers/classes.py — Class management
GET  /api/v1/s/{school_id}/classes
POST /api/v1/s/{school_id}/classes
GET  /api/v1/s/{school_id}/classes/{id}/students
GET  /api/v1/s/{school_id}/classes/{id}/scores
"""
import secrets, logging
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.core.deps import get_current_user, require_role

router = APIRouter(prefix="/api/v1/s/{school_id}/classes", tags=["Classes"])
log    = logging.getLogger("stem.classes")


class CreateClass(BaseModel):
    name:                   str
    grade_level:            int
    homeroom_teacher_id:    Optional[int] = None
    academic_year:          str = "2025-2026"


def _check_scope(school_id: int, current: dict):
    if current.get("role") in ("ADMIN", "PLATFORM_ADMIN"):
        return
    if current.get("school_id") != school_id:
        raise HTTPException(403, "Không thuộc trường này.")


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
