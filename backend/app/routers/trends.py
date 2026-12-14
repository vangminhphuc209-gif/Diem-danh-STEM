"""
app/routers/trends.py — Phân tích xu hướng vi phạm (thống kê + nhận xét AI).

GET /api/v1/s/{school_id}/trends/students/{student_id}?days=60&ai=true
    Xu hướng của 1 học sinh. Cán bộ trường, chính học sinh đó, hoặc phụ huynh đã
    liên kết. Nhận xét AI được viết theo vai trò người xem.

GET /api/v1/s/{school_id}/trends/repeat-violators?days=30&min_violation_days=3
    Danh sách học sinh vi phạm nhiều lần. GVCN chỉ thấy lớp mình chủ nhiệm.
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.deps import get_current_user, require_role, require_school_scope
from app.database import get_db
from app.routers.students import _check_student_record_access
from app.services.trend_analysis_service import (
    compute_student_trends,
    find_repeat_violators,
    generate_ai_insight,
)

router = APIRouter(prefix="/api/v1/s/{school_id}/trends", tags=["Trends"])


def _audience_for(role: Optional[str]) -> str:
    if role == "PARENT":
        return "PARENT"
    if role == "STUDENT":
        return "STUDENT"
    return "TEACHER"


def _homeroom_class_ids(conn, school_id: int, current: dict) -> list:
    uid = current.get("user_id") or current.get("id")
    rows = conn.execute(
        """SELECT id FROM classes
           WHERE school_id=? AND is_active=1
             AND (homeroom_teacher_id=? OR homeroom_teacher_id=(SELECT id FROM users WHERE school_id=? AND username=?))""",
        (school_id, uid, school_id, current.get("username")),
    ).fetchall()
    return [r["id"] for r in rows]


@router.get("/me")
async def my_trends(
    school_id: int,
    days: int = Query(60, ge=7, le=365),
    ai: bool = Query(False),
    current: dict = Depends(get_current_user),
):
    """Học sinh tự xem xu hướng của mình (không cần biết student_id)."""
    require_school_scope(school_id, current)
    if current.get("role") != "STUDENT":
        raise HTTPException(403, "Chỉ dành cho tài khoản học sinh.")
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT id FROM students WHERE user_id=? AND school_id=? AND COALESCE(is_deleted,0)=0",
            (current.get("user_id") or current.get("id"), school_id),
        ).fetchone()
    finally:
        conn.close()
    if not row:
        raise HTTPException(404, "Tài khoản chưa được gắn với hồ sơ học sinh.")
    return await student_trends(school_id, row["id"], days, ai, current)


@router.get("/students/{student_id}")
async def student_trends(
    school_id: int,
    student_id: int,
    days: int = Query(60, ge=7, le=365),
    ai: bool = Query(False, description="Kèm nhận xét và đề xuất bằng AI"),
    current: dict = Depends(get_current_user),
):
    require_school_scope(school_id, current)
    conn = get_db()
    try:
        student = conn.execute(
            """SELECT s.id, s.user_id, s.full_name, s.student_code, c.name AS class_name
               FROM students s LEFT JOIN classes c ON c.id = s.class_id
               WHERE s.id=? AND s.school_id=? AND COALESCE(s.is_deleted,0)=0""",
            (student_id, school_id),
        ).fetchone()
        if not student:
            raise HTTPException(404, "Không tìm thấy học sinh.")
        _check_student_record_access(conn, current, student)
        analysis = compute_student_trends(conn, school_id, student_id, days)
    finally:
        conn.close()

    result = {
        "student": {
            "id": student["id"],
            "full_name": student["full_name"],
            "student_code": student["student_code"],
            "class_name": student["class_name"],
        },
        **analysis,
    }
    if ai:
        audience = _audience_for(current.get("role"))
        result["ai_insight"] = await generate_ai_insight(analysis, audience)
        result["ai_insight"]["audience"] = audience
        result["ai_insight"]["note"] = (
            "Nhận xét do AI gợi ý từ số liệu đã ẩn danh — giáo viên cần xác minh trước khi áp dụng."
        )
    return result


@router.get("/repeat-violators")
async def repeat_violators(
    school_id: int,
    days: int = Query(30, ge=7, le=365),
    min_violation_days: int = Query(3, ge=1, le=100),
    class_id: Optional[int] = None,
    current: dict = Depends(require_role("TEACHER", "INSPECTOR", "HEADMASTER")),
):
    require_school_scope(school_id, current)
    conn = get_db()
    try:
        class_ids = None
        if current.get("role") == "TEACHER":
            own = _homeroom_class_ids(conn, school_id, current)
            if class_id is not None:
                if class_id not in own:
                    raise HTTPException(403, "Bạn chỉ xem được lớp mình chủ nhiệm.")
                class_ids = [class_id]
            else:
                class_ids = own
        elif class_id is not None:
            class_ids = [class_id]
        items = find_repeat_violators(conn, school_id, days, min_violation_days, class_ids)
    finally:
        conn.close()
    return {
        "period_days": days,
        "min_violation_days": min_violation_days,
        "total": len(items),
        "students": items,
    }
