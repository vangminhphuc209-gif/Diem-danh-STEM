"""
app/routers/emulation.py — Chấm điểm thi đua lớp theo tuần & ký duyệt của Hiệu trưởng.

Quy trình:
  1. Giám thị (INSPECTOR) chấm điểm chuyên cần, trang phục, nề nếp, điểm cộng cho từng lớp trong tuần.
     Hệ thống gợi ý số lượt đi trễ / vắng / lỗi đồng phục lấy từ dữ liệu điểm danh camera.
  2. Hiệu trưởng (HEADMASTER) xem bảng điểm tuần và KÝ DUYỆT (hoặc TRẢ LẠI kèm ghi chú).
     Phó Hiệu trưởng được xem nhưng không được ký duyệt.
  3. Chỉ bảng điểm đã ký duyệt mới được công bố cho giáo viên, học sinh, phụ huynh.
     Bảng đã duyệt bị khóa; muốn sửa, Hiệu trưởng phải mở khóa (trả lại).

GET  /api/v1/s/{school_id}/emulation/weeks/{year}/{week}                    — Bảng điểm tuần
PUT  /api/v1/s/{school_id}/emulation/weeks/{year}/{week}/classes/{class_id} — Giám thị chấm/sửa điểm 1 lớp
POST /api/v1/s/{school_id}/emulation/weeks/{year}/{week}/approve            — Hiệu trưởng ký duyệt
POST /api/v1/s/{school_id}/emulation/weeks/{year}/{week}/return             — Hiệu trưởng trả lại / mở khóa
"""
import json
import logging
from datetime import date, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.deps import get_current_user, require_role
from app.database import get_db

router = APIRouter(prefix="/api/v1/s/{school_id}/emulation", tags=["Emulation Scores"])
log = logging.getLogger("stem.emulation")

# Vai trò được xem cả bảng điểm chưa duyệt
REVIEW_ROLES = {"INSPECTOR", "HEADMASTER", "VICE_PRINCIPAL", "ADMIN", "PLATFORM_ADMIN"}


class ScoreInput(BaseModel):
    attendance_score: float = Field(0, ge=-1000, le=1000)
    uniform_score:    float = Field(0, ge=-1000, le=1000)
    discipline_score: float = Field(0, ge=-1000, le=1000)
    bonus_points:     float = Field(0, ge=-1000, le=1000)
    inspector_notes:  Optional[str] = Field(None, max_length=2000)


class ApproveInput(BaseModel):
    class_ids: Optional[List[int]] = None   # None = duyệt tất cả lớp đang chờ trong tuần
    note:      Optional[str] = Field(None, max_length=2000)


class ReturnInput(BaseModel):
    class_ids: Optional[List[int]] = None   # None = trả lại cả tuần
    note:      str = Field(..., min_length=3, max_length=2000)


def _check_scope(school_id: int, current: dict):
    if current.get("role") in ("ADMIN", "PLATFORM_ADMIN"):
        return
    if current.get("school_id") != school_id:
        raise HTTPException(403, "Không thuộc trường này.")


def _week_range(year: int, week: int):
    try:
        start = date.fromisocalendar(year, week, 1)
    except ValueError:
        raise HTTPException(422, "Tuần không hợp lệ (năm/tuần theo chuẩn ISO).")
    return start, start + timedelta(days=6)


def _caller_id(current: dict) -> Optional[int]:
    uid = current.get("user_id") or current.get("id")
    try:
        return int(uid) if uid is not None else None
    except (TypeError, ValueError):
        return None


def _deduct_rules(conn, school_id: int) -> dict:
    row = conn.execute("SELECT rules_config FROM schools WHERE id=?", (school_id,)).fetchone()
    try:
        rules = json.loads(row["rules_config"] or "{}") if row else {}
    except (TypeError, ValueError):
        rules = {}
    time_rules = rules.get("time_rules") if isinstance(rules.get("time_rules"), dict) else {}
    uniform_rules = rules.get("uniform_rules") if isinstance(rules.get("uniform_rules"), dict) else {}
    shirt = uniform_rules.get("shirt") if isinstance(uniform_rules.get("shirt"), dict) else {}
    return {
        "late": rules.get("late_deduct_points") or time_rules.get("late_deduct_points", 2),
        "absent": rules.get("absent_deduct_points", 5),
        "uniform": rules.get("violation_deduct_points") or shirt.get("violation_deduct_points", 3),
    }


def _suggestions(conn, school_id: int, start: date, end: date) -> dict:
    """Số lượt trễ / vắng / lỗi đồng phục mỗi lớp trong tuần, từ dữ liệu điểm danh."""
    rows = conn.execute(
        """
        SELECT s.class_id AS class_id,
               SUM(CASE WHEN a.status='LATE' THEN 1 ELSE 0 END)            AS late,
               SUM(CASE WHEN a.status='ABSENT' THEN 1 ELSE 0 END)          AS absent,
               SUM(CASE WHEN a.uniform_status='VIOLATION' THEN 1 ELSE 0 END) AS uniform
        FROM attendance_logs a JOIN students s ON s.id = a.student_id
        WHERE a.school_id=? AND a.date_only BETWEEN ? AND ?
          AND COALESCE(a.direction,'IN')='IN'
        GROUP BY s.class_id
        """,
        (school_id, start.isoformat(), end.isoformat()),
    ).fetchall()
    return {r["class_id"]: dict(r) for r in rows}


def _get_row(conn, school_id, class_id, year, week):
    return conn.execute(
        "SELECT * FROM discipline_scores WHERE school_id=? AND class_id=? AND year=? AND week_number=?",
        (school_id, class_id, year, week),
    ).fetchone()


@router.get("/weeks/{year}/{week}")
async def get_week_scores(school_id: int, year: int, week: int, current: dict = Depends(get_current_user)):
    _check_scope(school_id, current)
    start, end = _week_range(year, week)
    can_review = current.get("role") in REVIEW_ROLES
    conn = get_db()
    try:
        classes = conn.execute(
            "SELECT id, name, grade_level FROM classes WHERE school_id=? AND is_active=1 ORDER BY grade_level, name",
            (school_id,),
        ).fetchall()
        scores = {
            r["class_id"]: dict(r)
            for r in conn.execute(
                "SELECT * FROM discipline_scores WHERE school_id=? AND year=? AND week_number=?",
                (school_id, year, week),
            ).fetchall()
        }
        sugg = _suggestions(conn, school_id, start, end) if can_review else {}
        rules = _deduct_rules(conn, school_id) if can_review else {}

        items = []
        for c in classes:
            sc = scores.get(c["id"])
            if sc and not can_review and sc["headmaster_approval"] != "APPROVED":
                sc = None  # chưa ký duyệt → chưa công bố
            item = {"class_id": c["id"], "class_name": c["name"], "grade_level": c["grade_level"], "score": sc}
            if can_review:
                g = sugg.get(c["id"], {})
                late, absent, uni = int(g.get("late") or 0), int(g.get("absent") or 0), int(g.get("uniform") or 0)
                item["goi_y"] = {
                    "so_luot_tre": late, "so_luot_vang": absent, "so_loi_dong_phuc": uni,
                    "diem_tru_chuyen_can": late * rules["late"] + absent * rules["absent"],
                    "diem_tru_dong_phuc": uni * rules["uniform"],
                }
            items.append(item)

        statuses = [s["headmaster_approval"] for s in scores.values()]
        if not statuses:
            week_status = "CHUA_CHAM"
        elif "RETURNED" in statuses:
            week_status = "BI_TRA_LAI"
        elif "PENDING" in statuses:
            week_status = "CHO_DUYET"
        elif len(statuses) < len(classes):
            week_status = "DA_DUYET_MOT_PHAN"   # các lớp đã chấm đều đã duyệt, còn lớp chưa chấm
        else:
            week_status = "DA_DUYET"

        if not can_review:
            items = [i for i in items if i["score"]]
            items.sort(key=lambda i: -(i["score"]["total_points"] or 0))
        return {
            "year": year, "week": week,
            "from": start.isoformat(), "to": end.isoformat(),
            "trang_thai_tuan": week_status if can_review else ("DA_DUYET" if items else "CHUA_CONG_BO"),
            "classes": items,
        }
    finally:
        conn.close()


@router.put("/weeks/{year}/{week}/classes/{class_id}")
async def upsert_class_score(
    school_id: int, year: int, week: int, class_id: int, req: ScoreInput,
    current: dict = Depends(require_role("INSPECTOR")),
):
    """Giám thị chấm / sửa điểm thi đua của 1 lớp trong tuần. Bảng đã ký duyệt bị khóa."""
    _check_scope(school_id, current)
    _week_range(year, week)
    conn = get_db()
    try:
        cls = conn.execute("SELECT id FROM classes WHERE id=? AND school_id=?", (class_id, school_id)).fetchone()
        if not cls:
            raise HTTPException(404, "Không tìm thấy lớp trong trường.")
        total = req.attendance_score + req.uniform_score + req.discipline_score + req.bonus_points
        row = _get_row(conn, school_id, class_id, year, week)
        if row and row["headmaster_approval"] == "APPROVED":
            raise HTTPException(409, "Điểm tuần này đã được Hiệu trưởng ký duyệt và đã khóa. Cần Hiệu trưởng mở khóa trước khi sửa.")
        uid = _caller_id(current)
        if row:
            conn.execute(
                """UPDATE discipline_scores SET attendance_score=?, uniform_score=?, discipline_score=?,
                       bonus_points=?, total_points=?, inspector_id=?, inspector_notes=?,
                       headmaster_approval='PENDING', approved_at=NULL, approved_by=NULL,
                       updated_at=datetime('now','localtime')
                   WHERE id=?""",
                (req.attendance_score, req.uniform_score, req.discipline_score, req.bonus_points, total,
                 uid, req.inspector_notes, row["id"]),
            )
        else:
            conn.execute(
                """INSERT INTO discipline_scores (class_id, school_id, week_number, year, attendance_score,
                       uniform_score, discipline_score, bonus_points, total_points, inspector_id,
                       inspector_notes, headmaster_approval, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,'PENDING',datetime('now','localtime'))""",
                (class_id, school_id, week, year, req.attendance_score, req.uniform_score,
                 req.discipline_score, req.bonus_points, total, uid, req.inspector_notes),
            )
        conn.commit()
        return {"status": "success", "message": "Đã lưu điểm thi đua, chờ Hiệu trưởng ký duyệt.",
                "score": dict(_get_row(conn, school_id, class_id, year, week))}
    finally:
        conn.close()


def _target_rows(conn, school_id, year, week, class_ids, statuses):
    sql = (f"SELECT * FROM discipline_scores WHERE school_id=? AND year=? AND week_number=? "
           f"AND headmaster_approval IN ({','.join('?' * len(statuses))})")
    params = [school_id, year, week, *statuses]
    if class_ids:
        sql += f" AND class_id IN ({','.join('?' * len(class_ids))})"
        params.extend(class_ids)
    return conn.execute(sql, params).fetchall()


@router.post("/weeks/{year}/{week}/approve")
async def approve_week(
    school_id: int, year: int, week: int, req: ApproveInput,
    current: dict = Depends(require_role("HEADMASTER", allow_vice=False)),
):
    """Hiệu trưởng ký duyệt điện tử bảng điểm thi đua tuần → công bố."""
    _check_scope(school_id, current)
    _week_range(year, week)
    conn = get_db()
    try:
        rows = _target_rows(conn, school_id, year, week, req.class_ids, ("PENDING",))
        if not rows:
            raise HTTPException(409, "Không có điểm nào đang chờ ký duyệt trong tuần này.")
        uid = _caller_id(current)
        ids = [r["id"] for r in rows]
        conn.execute(
            f"""UPDATE discipline_scores SET headmaster_approval='APPROVED', approved_by=?,
                    approved_at=datetime('now','localtime'), headmaster_note=?
                WHERE id IN ({','.join('?' * len(ids))})""",
            (uid, req.note, *ids),
        )
        conn.commit()
        log.info(f"[EMULATION] HT #{uid} ký duyệt {len(ids)} lớp, tuần {week}/{year}, trường #{school_id}")
        return {"status": "success", "approved": len(ids),
                "message": f"Đã ký duyệt và công bố điểm thi đua {len(ids)} lớp tuần {week}/{year}."}
    finally:
        conn.close()


@router.post("/weeks/{year}/{week}/return")
async def return_week(
    school_id: int, year: int, week: int, req: ReturnInput,
    current: dict = Depends(require_role("HEADMASTER", allow_vice=False)),
):
    """Hiệu trưởng trả lại cho Giám thị chấm lại (kể cả mở khóa bảng đã duyệt), bắt buộc ghi lý do."""
    _check_scope(school_id, current)
    _week_range(year, week)
    conn = get_db()
    try:
        rows = _target_rows(conn, school_id, year, week, req.class_ids, ("PENDING", "APPROVED"))
        if not rows:
            raise HTTPException(409, "Không có điểm nào để trả lại trong tuần này.")
        ids = [r["id"] for r in rows]
        conn.execute(
            f"""UPDATE discipline_scores SET headmaster_approval='RETURNED', approved_by=NULL,
                    approved_at=NULL, headmaster_note=?
                WHERE id IN ({','.join('?' * len(ids))})""",
            (req.note, *ids),
        )
        conn.commit()
        return {"status": "success", "returned": len(ids),
                "message": f"Đã trả lại {len(ids)} lớp cho Giám thị chấm lại."}
    finally:
        conn.close()
