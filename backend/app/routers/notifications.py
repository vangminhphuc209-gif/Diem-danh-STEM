"""
app/routers/notifications.py — User Notifications API
Provides real-time role-based notification feed for Web and Mobile clients.
"""
import logging
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException

from app.database import get_db
from app.core.deps import get_current_user

router = APIRouter(prefix="/api/v1/notifications", tags=["Notifications"])
log    = logging.getLogger("stem.notifications")


@router.get("")
async def get_notifications(current: dict = Depends(get_current_user)):
    """Return contextual in-app notifications matching user role and school."""
    user_id = current.get("user_id")
    school_id = current.get("school_id")
    role = current.get("role", "STUDENT")

    notifications = []
    conn = get_db()
    try:
        now_str = datetime.now().strftime("%H:%M %d/%m/%Y")

        # 1. School Admin / Headmaster / Inspector alerts
        if role in ("HEADMASTER", "ADMIN", "PLATFORM_ADMIN", "INSPECTOR") and school_id:
            pending_reqs = conn.execute(
                "SELECT COUNT(*) FROM users WHERE school_id=? AND verified_status='PENDING_REVIEW'",
                (school_id,)
            ).fetchone()[0]
            if pending_reqs > 0:
                notifications.append({
                    "id": 1,
                    "title": "Yêu cầu gia nhập trường mới",
                    "content": f"Có {pending_reqs} tài khoản đang chờ Ban Giám Hiệu xét duyệt gia nhập trường.",
                    "category": "APPROVALS",
                    "isRead": False,
                    "createdAt": now_str
                })

            pending_disputes = conn.execute(
                "SELECT COUNT(*) FROM disputes WHERE school_id=? AND status='PENDING'",
                (school_id,)
            ).fetchone()[0]
            if pending_disputes > 0:
                notifications.append({
                    "id": 2,
                    "title": "Khiếu nại nề nếp cần xử lý",
                    "content": f"Có {pending_disputes} khiếu nại nề nếp đang chờ đối chiếu và xử lý.",
                    "category": "APPROVALS",
                    "isRead": False,
                    "createdAt": now_str
                })

        # 2. Teacher alerts
        elif role == "TEACHER" and school_id:
            pending_leaves = conn.execute("""
                SELECT COUNT(l.id) FROM leave_requests l
                JOIN students s ON l.student_id = s.id
                JOIN classes c ON s.class_id = c.id
                WHERE l.school_id=? AND l.status='PENDING'
                  AND c.homeroom_teacher_id=?
            """, (school_id, user_id)).fetchone()[0]
            if pending_leaves > 0:
                notifications.append({
                    "id": 3,
                    "title": "Đơn xin nghỉ phép lớp phụ trách",
                    "content": f"Có {pending_leaves} đơn xin nghỉ phép từ phụ huynh/học sinh cần GVCN phê duyệt.",
                    "category": "CLASS_UPDATES",
                    "isRead": False,
                    "createdAt": now_str
                })

        # 3. Student / Parent alerts
        elif role in ("STUDENT", "PARENT") and school_id:
            recent_logs = []
            if role == "STUDENT":
                stu = conn.execute("SELECT id FROM students WHERE user_id=? AND school_id=?", (user_id, school_id)).fetchone()
                if stu:
                    recent_logs = conn.execute("""
                        SELECT timestamp, status FROM attendance_logs
                        WHERE student_id=? AND school_id=?
                        ORDER BY timestamp DESC LIMIT 3
                    """, (stu["id"], school_id)).fetchall()
            elif role == "PARENT":
                recent_logs = conn.execute("""
                    SELECT a.timestamp, a.status, s.full_name
                    FROM attendance_logs a
                    JOIN students s ON a.student_id = s.id
                    WHERE a.school_id=? AND s.id IN (
                        SELECT student_id FROM parent_student_links WHERE parent_user_id=?
                    )
                    ORDER BY a.timestamp DESC LIMIT 3
                """, (school_id, user_id)).fetchall()

            for idx, r in enumerate(recent_logs, start=10):
                d = dict(r)
                st_label = "Đúng giờ ✅" if d.get("status") == "ON_TIME" else ("Đi trễ ⚠️" if d.get("status") == "LATE" else d.get("status"))
                time_str = d.get("timestamp", "").replace("T", " ")[:16]
                child_name = f" ({d['full_name']})" if "full_name" in d else ""
                notifications.append({
                    "id": idx,
                    "title": f"Ghi nhận điểm danh{child_name}",
                    "content": f"Hệ thống Camera AI ghi nhận lúc {time_str}: Trạng thái {st_label}.",
                    "category": "ATTENDANCE",
                    "isRead": False,
                    "createdAt": time_str
                })

        # Default system announcement if empty
        if not notifications:
            notifications.append({
                "id": 99,
                "title": "Hệ thống điểm danh trực tuyến",
                "content": "Kết nối thành công với máy chủ. Hệ thống sẵn sàng phục vụ điểm danh thời gian thực.",
                "category": "ALL",
                "isRead": True,
                "createdAt": now_str
            })

        return {"status": "success", "data": notifications}
    finally:
        conn.close()


@router.put("/{notification_id}/read")
async def mark_notification_read(notification_id: int, current: dict = Depends(get_current_user)):
    return {"status": "success", "message": f"Đã đánh dấu thông báo #{notification_id} đã đọc."}


@router.put("/read-all")
async def mark_all_notifications_read(current: dict = Depends(get_current_user)):
    return {"status": "success", "message": "Đã đánh dấu tất cả thông báo đã đọc."}
