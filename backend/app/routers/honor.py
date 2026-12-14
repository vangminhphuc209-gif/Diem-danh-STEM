"""
app/routers/honor.py — Honor Board & Attendance Flame Streaks API
Cung cấp dữ liệu Bảng Vinh Danh, Chuỗi Lửa Chuyên Cần & Xếp Hạng Lớp Học.
"""
import logging
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import get_db
from app.core.deps import get_current_user_optional

router = APIRouter(prefix="/api/v1/s/{school_id}/honor", tags=["Honor Board & Streaks"])
log    = logging.getLogger("stem.honor")


def get_flame_tier(streak: int) -> Dict[str, Any]:
    """
    Xác định cấp độ ngọn lửa dựa trên số ngày chuyên cần đúng giờ liên tiếp:
    - 0 ngày: Chưa có lửa (Chưa kích hoạt)
    - 1 - 2 ngày: Lửa Mầm (Xanh lơ)
    - 3 - 6 ngày: Lửa Xanh Lá (Emerald Flame)
    - 7 - 13 ngày: Lửa Cam (Amber Flame)
    - 14 - 29 ngày: Lửa Đỏ (Crimson Inferno)
    - 30+ ngày: Lửa Tím Tối Thượng (Cosmic Amethyst)
    """
    if streak >= 30:
        return {
            "tier": "PURPLE",
            "tier_name": "Lửa Tím Tối Thượng",
            "title": "Huyền Thoại Chuyên Cần",
            "color": "purple",
            "gradient": "from-purple-500 via-fuchsia-500 to-indigo-500",
            "badge_color": "bg-purple-500/20 text-purple-300 border-purple-500/40",
            "glow": "shadow-lg shadow-purple-500/40",
            "badge_icon": "🟣🔥",
            "min_days": 30,
            "next_target": None,
            "days_left": 0
        }
    elif streak >= 14:
        return {
            "tier": "RED",
            "tier_name": "Lửa Đỏ Rực",
            "title": "Chiến Thần Đúng Giờ",
            "color": "red",
            "gradient": "from-red-500 via-rose-500 to-orange-600",
            "badge_color": "bg-red-500/20 text-red-300 border-red-500/40",
            "glow": "shadow-lg shadow-red-500/40",
            "badge_icon": "🔴🔥",
            "min_days": 14,
            "next_target": 30,
            "days_left": 30 - streak
        }
    elif streak >= 7:
        return {
            "tier": "ORANGE",
            "tier_name": "Lửa Cam Nhiệt Huyết",
            "title": "Tinh Hoa Chuyên Cần",
            "color": "orange",
            "gradient": "from-orange-500 via-amber-500 to-yellow-500",
            "badge_color": "bg-amber-500/20 text-amber-300 border-amber-500/40",
            "glow": "shadow-lg shadow-orange-500/30",
            "badge_icon": "🟠🔥",
            "min_days": 7,
            "next_target": 14,
            "days_left": 14 - streak
        }
    elif streak >= 3:
        return {
            "tier": "GREEN",
            "tier_name": "Lửa Xanh Lá",
            "title": "Bền Bỉ Vươn Lên",
            "color": "green",
            "gradient": "from-emerald-500 via-green-500 to-teal-500",
            "badge_color": "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
            "glow": "shadow-lg shadow-emerald-500/30",
            "badge_icon": "🟢🔥",
            "min_days": 3,
            "next_target": 7,
            "days_left": 7 - streak
        }
    elif streak >= 1:
        return {
            "tier": "BLUE",
            "tier_name": "Lửa Mầm",
            "title": "Khởi Đầu Tích Cực",
            "color": "blue",
            "gradient": "from-sky-500 to-blue-600",
            "badge_color": "bg-blue-500/20 text-blue-300 border-blue-500/30",
            "glow": "shadow-md shadow-blue-500/20",
            "badge_icon": "🕯️",
            "min_days": 1,
            "next_target": 3,
            "days_left": 3 - streak
        }
    else:
        return {
            "tier": "NONE",
            "tier_name": "Chưa Có Lửa",
            "title": "Hãy Đi Học Đúng Giờ",
            "color": "gray",
            "gradient": "from-gray-600 to-slate-700",
            "badge_color": "bg-white/5 text-gray-400 border-white/10",
            "glow": "",
            "badge_icon": "❄️",
            "min_days": 0,
            "next_target": 3,
            "days_left": 3
        }


def _compute_streak_from_days(day_rows) -> int:
    """
    Tính chuỗi lửa từ danh sách ngày đã tổng hợp theo thứ tự date_only DESC.
    Mỗi phần tử có dạng (has_violation, has_on_time, all_excused) hoặc sqlite3.Row tương ứng.
    """
    streak = 0
    for idx, r in enumerate(day_rows):
        if idx >= 90:
            break
        has_violation = bool(r["has_violation"])
        has_on_time = bool(r["has_on_time"])
        all_excused = bool(r["all_excused"])

        # 1. Nếu có bất kỳ vi phạm nào trong ngày -> CẢ NGÀY BỊ HUỶ HỢP LỆ -> Dập tắt chuỗi!
        if has_violation:
            break

        # 2. Nếu cả ngày là nghỉ có phép -> Bảo lưu chuỗi (không dập tắt, tiếp tục ngày trước)
        if all_excused:
            continue

        # 3. Cả ngày đúng giờ và nề nếp tuyệt đối -> +1 ngày chuỗi lửa!
        if has_on_time:
            streak += 1
        else:
            break
    return streak


def _calculate_streak(conn, student_id: int, school_id: int) -> int:
    """
    Tính số ngày chuyên cần đúng giờ liên tục gần nhất theo tiêu chuẩn:
    NGUYÊN CẢ 1 NGÀY HỢP LỆ (Whole Day Validity):
    1. Trong ngày đó phải có mặt đúng giờ (ít nhất 1 log ON_TIME).
    2. CẢ NGÀY KHÔNG ĐƯỢC CÓ BẤT KỲ LỖI NÀO:
       - Không có log LATE (đi muộn dù chỉ 1 lần/1 tiết).
       - Không có log ABSENT (vắng mặt/trốn tiết).
       - Không có vi phạm đồng phục (uniform_status == 'VIOLATION').
       - Không có cảnh báo giả mạo (spoof_status == 'FAILED').
    3. Nếu trong ngày đó có DÙ CHỈ 1 VI PHẠM -> CẢ NGÀY KHÔNG HỢP LỆ -> Chuỗi lửa bị dập tắt!
    4. Nếu cả ngày học sinh nghỉ có phép hợp lệ (tất cả logs là EXCUSED) -> Bảo lưu chuỗi, không bị dập tắt.
    """
    day_rows = conn.execute("""
        SELECT
            date_only,
            MAX(CASE WHEN status IN ('LATE', 'ABSENT') OR uniform_status = 'VIOLATION' OR spoof_status = 'FAILED' THEN 1 ELSE 0 END) AS has_violation,
            MAX(CASE WHEN status = 'ON_TIME' THEN 1 ELSE 0 END) AS has_on_time,
            MIN(CASE WHEN status = 'EXCUSED' THEN 1 ELSE 0 END) AS all_excused
        FROM attendance_logs
        WHERE student_id=? AND school_id=?
        GROUP BY date_only
        ORDER BY date_only DESC
        LIMIT 90
    """, (student_id, school_id)).fetchall()
    return _compute_streak_from_days(day_rows)


@router.get("")
async def get_honor_board(
    school_id: int,
    current: Optional[dict] = Depends(get_current_user_optional)
):
    """
    Lấy toàn bộ dữ liệu Bảng Vinh Danh:
    1. my_streak: Chuỗi lửa của học sinh đang đăng nhập.
    2. streak_leaders: Top học sinh chuỗi lửa dài nhất toàn trường.
    3. points_leaders: Top học sinh điểm nề nếp rèn luyện cao nhất (100đ).
    4. class_rankings: Bảng xếp hạng thi đua tuần giữa các lớp.
    """
    conn = get_db()
    try:
        user_id = current.get("user_id") if current else None
        role = current.get("role") if current else None

        # ── 1. Thành tích chuỗi lửa cá nhân (Nếu là học sinh) ──
        my_streak_info = None
        if user_id and role == "STUDENT":
            stu = conn.execute("""
                SELECT s.id, s.student_code, s.full_name, s.current_points, c.name as class_name
                FROM students s
                LEFT JOIN classes c ON s.class_id = c.id
                WHERE s.user_id=? AND s.school_id=? AND COALESCE(s.is_deleted, 0)=0
            """, (user_id, school_id)).fetchone()

            if stu:
                # Tính tổng ngày học hoàn hảo & chuỗi lửa trong 1 truy vấn duy nhất
                stu_days = conn.execute("""
                    SELECT
                        date_only,
                        MAX(CASE WHEN status IN ('LATE', 'ABSENT') OR uniform_status = 'VIOLATION' OR spoof_status = 'FAILED' THEN 1 ELSE 0 END) AS has_violation,
                        MAX(CASE WHEN status = 'ON_TIME' THEN 1 ELSE 0 END) AS has_on_time,
                        MIN(CASE WHEN status = 'EXCUSED' THEN 1 ELSE 0 END) AS all_excused
                    FROM attendance_logs
                    WHERE student_id=? AND school_id=?
                    GROUP BY date_only
                    ORDER BY date_only DESC
                """, (stu["id"], school_id)).fetchall()

                perfect_days = sum(1 for r in stu_days if r["has_on_time"] and not r["has_violation"])
                cur_streak = _compute_streak_from_days(stu_days)
                tier_info = get_flame_tier(cur_streak)
                my_streak_info = {
                    "student_id": stu["id"],
                    "student_code": stu["student_code"],
                    "full_name": stu["full_name"],
                    "class_name": stu["class_name"] or "Chưa xếp lớp",
                    "current_points": stu["current_points"],
                    "current_streak": cur_streak,
                    "total_on_time_days": perfect_days,
                    "flame": tier_info
                }

        # ── 2. Top Học Sinh Chuỗi Lửa Cao Nhất Toàn Trường ──
        all_students = conn.execute("""
            SELECT s.id, s.student_code, s.full_name, s.current_points, c.name as class_name
            FROM students s
            LEFT JOIN classes c ON s.class_id = c.id
            WHERE s.school_id=? AND s.is_active=1 AND COALESCE(s.is_deleted, 0)=0
        """, (school_id,)).fetchall()

        days_by_student: Dict[int, List[Any]] = {}
        if all_students:
            bulk_days = conn.execute("""
                SELECT
                    a.student_id,
                    a.date_only,
                    MAX(CASE WHEN a.status IN ('LATE', 'ABSENT') OR a.uniform_status = 'VIOLATION' OR a.spoof_status = 'FAILED' THEN 1 ELSE 0 END) AS has_violation,
                    MAX(CASE WHEN a.status = 'ON_TIME' THEN 1 ELSE 0 END) AS has_on_time,
                    MIN(CASE WHEN a.status = 'EXCUSED' THEN 1 ELSE 0 END) AS all_excused
                FROM attendance_logs a
                JOIN students s ON s.id = a.student_id
                WHERE a.school_id=? AND s.school_id=? AND s.is_active=1 AND COALESCE(s.is_deleted, 0)=0
                GROUP BY a.student_id, a.date_only
                ORDER BY a.student_id ASC, a.date_only DESC
            """, (school_id, school_id)).fetchall()
            for r in bulk_days:
                sid = r["student_id"]
                bucket = days_by_student.get(sid)
                if bucket is None:
                    days_by_student[sid] = [r]
                elif len(bucket) < 90:
                    bucket.append(r)

        streak_list = []
        for s in all_students:
            strk = _compute_streak_from_days(days_by_student.get(s["id"], ()))
            tier = get_flame_tier(strk)
            streak_list.append({
                "student_id": s["id"],
                "student_code": s["student_code"],
                "full_name": s["full_name"],
                "class_name": s["class_name"] or "—",
                "current_points": s["current_points"],
                "streak": strk,
                "flame": tier
            })

        # Sắp xếp giảm dần theo streak, sau đó theo điểm rèn luyện
        streak_list.sort(
            key=lambda x: (x["streak"], x["current_points"] if x["current_points"] is not None else 0),
            reverse=True,
        )
        streak_leaders = streak_list[:10]

        # ── 3. Top Học Sinh Điểm Nề Nếp Cao Nhất ──
        points_leaders_rows = conn.execute("""
            SELECT s.id, s.student_code, s.full_name, s.current_points, c.name as class_name
            FROM students s
            LEFT JOIN classes c ON s.class_id = c.id
            WHERE s.school_id=? AND s.is_active=1 AND COALESCE(s.is_deleted, 0)=0
            ORDER BY s.current_points DESC, s.full_name ASC
            LIMIT 10
        """, (school_id,)).fetchall()

        points_leaders = [
            {
                "student_id": r["id"],
                "student_code": r["student_code"],
                "full_name": r["full_name"],
                "class_name": r["class_name"] or "—",
                "current_points": r["current_points"],
            }
            for r in points_leaders_rows
        ]

        # ── 4. Xếp Hạng Thi Đua Giữa Các Lớp (Tập Thể) ──
        # Lấy điểm thi đua tuần gần nhất nếu có, hoặc tính trung bình điểm nề nếp của lớp
        class_rows = conn.execute("""
            SELECT c.id, c.name, c.grade_level, u.full_name as teacher_name
            FROM classes c
            LEFT JOIN users u ON c.homeroom_teacher_id = u.id
            WHERE c.school_id=? AND c.is_active=1
        """, (school_id,)).fetchall()

        class_rankings = []
        if class_rows:
            class_stats_rows = conn.execute("""
                SELECT class_id, COUNT(*) as student_count, AVG(current_points) as avg_points
                FROM students
                WHERE school_id=? AND is_active=1 AND COALESCE(is_deleted, 0)=0 AND class_id IS NOT NULL
                GROUP BY class_id
            """, (school_id,)).fetchall()
            class_stats = {r["class_id"]: r for r in class_stats_rows}

            score_rows = conn.execute("""
                SELECT class_id, total_points
                FROM discipline_scores
                WHERE school_id=?
                ORDER BY year DESC, week_number DESC
            """, (school_id,)).fetchall()
            latest_scores: Dict[int, Any] = {}
            for r in score_rows:
                cid = r["class_id"]
                if cid not in latest_scores:
                    latest_scores[cid] = r["total_points"]

            enriched_classes = []
            for c in class_rows:
                cid = c["id"]
                st = class_stats.get(cid)
                student_count = st["student_count"] if st else 0
                avg_points = st["avg_points"] if st else None
                latest_score = latest_scores.get(cid)
                enriched_classes.append((c, student_count, avg_points, latest_score))

            enriched_classes.sort(
                key=lambda item: (
                    item[3] is not None,
                    item[3] if item[3] is not None else 0,
                    item[2] is not None,
                    item[2] if item[2] is not None else 0,
                ),
                reverse=True,
            )

            for rank, (c, student_count, avg_points, latest_score) in enumerate(enriched_classes, 1):
                score = latest_score if latest_score is not None else (round(avg_points, 1) if avg_points is not None else 100)
                class_rankings.append({
                    "rank": rank,
                    "class_id": c["id"],
                    "class_name": c["name"],
                    "grade_level": c["grade_level"],
                    "teacher_name": c["teacher_name"] or "Chưa phân công",
                    "student_count": student_count,
                    "score": score
                })

        return {
            "status": "success",
            "data": {
                "my_streak": my_streak_info,
                "streak_leaders": streak_leaders,
                "points_leaders": points_leaders,
                "class_rankings": class_rankings,
            }
        }
    finally:
        conn.close()
