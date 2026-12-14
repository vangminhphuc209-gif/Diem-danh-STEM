"""
app/routers/notifications.py — User Notifications API
Provides real-time role-based notification feed for Web and Mobile clients.
"""
import logging
import sqlite3
from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException

from app.database import get_db
from app.core.deps import get_current_user

router = APIRouter(prefix="/api/v1/notifications", tags=["Notifications"])
log    = logging.getLogger("stem.notifications")


def _resolve_user_id(current: dict) -> Optional[Any]:
    uid = current.get("user_id")
    if uid is None or uid == "":
        uid = current.get("id")
    if uid is None or uid == "":
        uid = current.get("sub")
    if uid is None or uid == "":
        return None
    if isinstance(uid, str) and uid.isdigit():
        return int(uid)
    return uid


def _user_key(current: dict) -> str:
    uid = _resolve_user_id(current)
    return str(uid) if uid is not None else "0"


def _ensure_notif_read_table(conn) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS notification_reads (
            user_id         TEXT NOT NULL,
            notification_id TEXT NOT NULL,
            read_at         TEXT DEFAULT (datetime('now','localtime')),
            PRIMARY KEY (user_id, notification_id)
        )
    """)


def _to_iso_timestamp(val: Optional[str], fallback_iso: str) -> str:
    if not val:
        return fallback_iso
    raw = str(val).strip()
    if not raw:
        return fallback_iso
    try:
        normalized = raw.replace(" ", "T", 1) if len(raw) >= 13 and raw[10] == " " else raw
        dt = datetime.fromisoformat(normalized)
        return dt.isoformat(timespec="seconds")
    except Exception:
        return fallback_iso


def _build_notifications(conn, current: dict) -> List[Dict[str, Any]]:
    user_id = _resolve_user_id(current)
    school_id = current.get("school_id")
    role = current.get("role", "STUDENT")

    notifications: List[Dict[str, Any]] = []
    now_dt = datetime.now()
    now_iso = now_dt.isoformat(timespec="seconds")
    today_str = now_dt.strftime("%Y-%m-%d")

    # 1. School Admin / Headmaster / Inspector alerts
    if role in ("HEADMASTER", "VICE_PRINCIPAL", "ADMIN", "PLATFORM_ADMIN", "INSPECTOR") and school_id:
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
                "createdAt": now_iso,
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
                "createdAt": now_iso,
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
                "createdAt": now_iso,
            })

        # Báo về cho GVCN học sinh lớp mình bị trừ điểm / vi phạm hôm nay
        teacher_violations = conn.execute("""
            SELECT a.id, s.full_name, s.student_code, c.name as class_name,
                   a.violation_details, a.points_deducted, a.timestamp
            FROM attendance_logs a
            JOIN students s ON a.student_id = s.id
            JOIN classes c ON s.class_id = c.id
            WHERE a.school_id=? AND a.date_only=? AND c.homeroom_teacher_id=?
              AND (
                  a.status = 'LATE'
                  OR a.uniform_status = 'VIOLATION'
                  OR a.points_deducted > 0
                  OR (a.violation_details IS NOT NULL AND a.violation_details != '')
              )
            ORDER BY a.id DESC LIMIT 5
        """, (school_id, today_str, user_id)).fetchall()

        for tv in teacher_violations:
            ts_raw = tv["timestamp"] or ""
            time_str = ts_raw[11:16] if len(ts_raw) >= 16 else ts_raw
            pts_txt = f" (bị trừ {tv['points_deducted']} điểm)" if tv["points_deducted"] else ""
            notifications.append({
                "id": 1000 + tv["id"],
                "title": f"⚠️ Vi phạm nề nếp: {tv['full_name']} ({tv['class_name']})",
                "content": f"Lúc {time_str}: {tv['violation_details'] or 'Vi phạm quy định'}{pts_txt}.",
                "category": "DISCIPLINE",
                "isRead": False,
                "createdAt": _to_iso_timestamp(ts_raw, now_iso),
            })

    # 2.1 Báo về cho Đoàn Thanh Niên & Giám Thị (Tổng hợp số điểm bị trừ của từng lớp)
    if school_id and role in ("INSPECTOR", "HEADMASTER", "VICE_PRINCIPAL", "ADMIN", "PLATFORM_ADMIN"):
        dtn_stats = conn.execute("""
            SELECT COUNT(a.id) as total_viol,
                   SUM(COALESCE(a.points_deducted, 0)) as total_pts,
                   COUNT(DISTINCT s.class_id) as class_count
            FROM attendance_logs a
            JOIN students s ON a.student_id = s.id
            WHERE a.school_id=? AND a.date_only=?
              AND (
                  a.status = 'LATE'
                  OR a.uniform_status = 'VIOLATION'
                  OR a.points_deducted > 0
                  OR (a.violation_details IS NOT NULL AND a.violation_details != '')
              )
        """, (school_id, today_str)).fetchone()

        if dtn_stats and dtn_stats["total_viol"] > 0:
            notifications.append({
                "id": 999,
                "title": "📋 Báo Cáo Đoàn Thanh Niên / Giám Thị Hôm Nay",
                "content": f"Hôm nay ghi nhận {dtn_stats['total_viol']} lượt vi phạm tại {dtn_stats['class_count']} lớp. Tổng số điểm bị trừ: -{dtn_stats['total_pts'] or 0} điểm.",
                "category": "DISCIPLINE",
                "isRead": False,
                "createdAt": now_iso,
            })

    # 3. Cảnh Báo An Ninh Cổng Trường (Phát Hiện Người Lạ & Camera Bị Che Khuất)
    if school_id and role in ("HEADMASTER", "VICE_PRINCIPAL", "ADMIN", "PLATFORM_ADMIN", "INSPECTOR", "TEACHER"):
        try:
            alerts = conn.execute("""
                SELECT sa.id, sa.alert_type, sa.title, sa.description, sa.direction, sa.proof_image_url, sa.timestamp,
                       COALESCE(cs.name, 'Trạm Camera') as station_name
                FROM security_alerts sa
                LEFT JOIN camera_stations cs ON sa.camera_station_id = cs.id
                WHERE sa.school_id=? AND sa.alert_type IN ('STRANGER', 'CAMERA_OCCLUSION') AND sa.date_only=?
                ORDER BY sa.id DESC LIMIT 10
            """, (school_id, today_str)).fetchall()

            for a in alerts:
                a_dict = dict(a)
                ts_raw = a_dict.get("timestamp", "")
                time_part = ts_raw.replace("T", " ")[:16]
                if a_dict.get("alert_type") == "CAMERA_OCCLUSION":
                    notif_title = "🚨 Cảnh Báo: Camera Bị Che Khuất"
                    notif_content = f"{time_part} — {a_dict['description']}"
                else:
                    dir_tag = "Lượt Ra Về" if a_dict.get("direction") == "OUT" else "Lượt Vào Cổng"
                    notif_title = "🚨 Cảnh Báo An Ninh: Phát Hiện Người Lạ"
                    notif_content = f"{time_part} — Tại {a_dict['station_name']} ({dir_tag}): {a_dict['description']}"

                notifications.append({
                    "id": f"sec_{a_dict['id']}",
                    "title": notif_title,
                    "content": notif_content,
                    "category": "SECURITY",
                    "proof_image_url": a_dict.get("proof_image_url"),
                    "isRead": False,
                    "createdAt": _to_iso_timestamp(ts_raw, now_iso),
                })
        except Exception as _e:
            log.warning(f"Lỗi truy vấn security_alerts: {_e}")

    # 4. Student / Parent notifications (Điểm danh, đơn xin nghỉ phép, khiếu nại)
    elif role in ("STUDENT", "PARENT") and school_id and user_id:
        student_rows = []
        if role == "STUDENT":
            student_rows = conn.execute("""
                SELECT id, full_name FROM students
                WHERE school_id=? AND user_id=? AND COALESCE(is_deleted, 0)=0
            """, (school_id, user_id)).fetchall()
            if not student_rows:
                u_row = conn.execute("SELECT student_code FROM users WHERE id=?", (user_id,)).fetchone()
                if u_row and u_row["student_code"]:
                    student_rows = conn.execute("""
                        SELECT id, full_name FROM students
                        WHERE school_id=? AND student_code=? AND COALESCE(is_deleted, 0)=0
                    """, (school_id, u_row["student_code"])).fetchall()
        else:
            u_row = conn.execute("SELECT phone FROM users WHERE id=?", (user_id,)).fetchone()
            parent_phone = (u_row["phone"] if u_row else None) or ""
            student_rows = conn.execute("""
                SELECT id, full_name FROM students
                WHERE school_id=? AND COALESCE(is_deleted, 0)=0
                  AND (
                      id IN (SELECT student_id FROM parent_student_links WHERE parent_user_id=?)
                      OR (? != '' AND parent_phone=?)
                  )
            """, (school_id, user_id, parent_phone, parent_phone)).fetchall()

        if student_rows:
            stu_map = {r["id"]: r["full_name"] for r in student_rows}
            stu_ids = list(stu_map.keys())
            placeholders = ",".join("?" for _ in stu_ids)

            att_rows = conn.execute(f"""
                SELECT id, student_id, timestamp, date_only, direction, status,
                       uniform_status, violation_details, points_deducted
                FROM attendance_logs
                WHERE school_id=? AND student_id IN ({placeholders})
                  AND date_only >= date('now', 'localtime', '-14 days')
                ORDER BY id DESC LIMIT 5
            """, (school_id, *stu_ids)).fetchall()

            status_labels = {
                "ON_TIME": "Đúng giờ",
                "LATE": "Đi muộn",
                "ABSENT": "Vắng mặt",
                "EXCUSED": "Nghỉ có phép",
            }
            for a in att_rows:
                stu_name = stu_map.get(a["student_id"], "Học sinh")
                ts_raw = a["timestamp"] or ""
                time_hhmm = ts_raw[11:16] if len(ts_raw) >= 16 else ts_raw
                dir_label = "Ra về" if a["direction"] == "OUT" else "Vào cổng"
                st_label = status_labels.get(a["status"], a["status"] or "Ghi nhận")
                has_issue = (
                    a["status"] in ("LATE", "ABSENT")
                    or a["uniform_status"] == "VIOLATION"
                    or (a["points_deducted"] or 0) > 0
                )
                title = (
                    f"⏰ {stu_name}: {st_label} ({dir_label})"
                    if has_issue
                    else f"✅ Điểm danh {dir_label.lower()}: {stu_name}"
                )
                extra = ""
                if a["violation_details"]:
                    extra += f" — {a['violation_details']}"
                if a["points_deducted"]:
                    extra += f" (-{a['points_deducted']} điểm)"
                notifications.append({
                    "id": f"att_{a['id']}",
                    "title": title,
                    "content": f"Lúc {time_hhmm} ngày {a['date_only']}: Trạng thái {st_label}{extra}.",
                    "category": "ATTENDANCE",
                    "isRead": False,
                    "createdAt": _to_iso_timestamp(ts_raw, now_iso),
                })

            leave_rows = conn.execute(f"""
                SELECT id, student_id, start_date, end_date, reason, status, approved_at, created_at
                FROM leave_requests
                WHERE school_id=? AND student_id IN ({placeholders})
                ORDER BY id DESC LIMIT 5
            """, (school_id, *stu_ids)).fetchall()

            for lr in leave_rows:
                stu_name = stu_map.get(lr["student_id"], "Học sinh")
                lr_status = lr["status"] or "PENDING"
                if lr_status == "APPROVED":
                    lr_title = f"📝 Đơn xin nghỉ phép đã duyệt — {stu_name}"
                elif lr_status == "REJECTED":
                    lr_title = f"❌ Đơn xin nghỉ phép bị từ chối — {stu_name}"
                else:
                    lr_title = f"🕒 Đơn xin nghỉ phép đang chờ duyệt — {stu_name}"
                notifications.append({
                    "id": f"leave_{lr['id']}",
                    "title": lr_title,
                    "content": f"Từ {lr['start_date']} đến {lr['end_date']}: {lr['reason']}",
                    "category": "ATTENDANCE",
                    "isRead": False,
                    "createdAt": _to_iso_timestamp(lr["approved_at"] or lr["created_at"], now_iso),
                })

            dispute_rows = conn.execute(f"""
                SELECT id, student_id, reason, status, resolution_note, updated_at, created_at
                FROM disputes
                WHERE school_id=? AND student_id IN ({placeholders})
                ORDER BY id DESC LIMIT 5
            """, (school_id, *stu_ids)).fetchall()

            for disp in dispute_rows:
                stu_name = stu_map.get(disp["student_id"], "Học sinh")
                d_status = disp["status"] or "PENDING"
                if d_status == "APPROVED":
                    d_title = f"⚖️ Khiếu nại đã được chấp nhận — {stu_name}"
                elif d_status == "REJECTED":
                    d_title = f"⚖️ Khiếu nại không được chấp nhận — {stu_name}"
                else:
                    d_title = f"⚖️ Khiếu nại đang chờ xử lý — {stu_name}"
                note_txt = f" ({disp['resolution_note']})" if disp["resolution_note"] else ""
                notifications.append({
                    "id": f"disp_{disp['id']}",
                    "title": d_title,
                    "content": f"{disp['reason']}{note_txt}",
                    "category": "ATTENDANCE",
                    "isRead": False,
                    "createdAt": _to_iso_timestamp(disp["updated_at"] or disp["created_at"], now_iso),
                })

    return notifications


@router.get("")
async def get_notifications(current: dict = Depends(get_current_user)):
    """Return contextual in-app notifications matching user role and school."""
    conn = get_db()
    try:
        notifications = _build_notifications(conn, current)
        ukey = _user_key(current)
        try:
            read_rows = conn.execute(
                "SELECT notification_id FROM notification_reads WHERE user_id=?",
                (ukey,)
            ).fetchall()
            read_ids = {str(r["notification_id"]) for r in read_rows}
        except sqlite3.OperationalError as exc:
            if "no such table" in str(exc).lower():
                read_ids = set()
            else:
                raise
        for item in notifications:
            item["isRead"] = str(item["id"]) in read_ids
        return {"status": "success", "data": notifications}
    finally:
        conn.close()


@router.put("/read-all")
async def mark_all_notifications_read(current: dict = Depends(get_current_user)):
    conn = get_db()
    try:
        _ensure_notif_read_table(conn)
        ukey = _user_key(current)
        notifications = _build_notifications(conn, current)
        for item in notifications:
            conn.execute(
                """
                INSERT OR REPLACE INTO notification_reads (user_id, notification_id, read_at)
                VALUES (?, ?, datetime('now','localtime'))
                """,
                (ukey, str(item["id"]))
            )
        conn.commit()
        return {"status": "success", "message": "Đã đánh dấu tất cả thông báo đã đọc."}
    finally:
        conn.close()


@router.put("/{notification_id}/read")
async def mark_notification_read(notification_id: str, current: dict = Depends(get_current_user)):
    nid = str(notification_id or "").strip()
    if not nid:
        raise HTTPException(422, "notification_id không hợp lệ.")
    conn = get_db()
    try:
        _ensure_notif_read_table(conn)
        ukey = _user_key(current)
        conn.execute(
            """
            INSERT OR REPLACE INTO notification_reads (user_id, notification_id, read_at)
            VALUES (?, ?, datetime('now','localtime'))
            """,
            (ukey, nid)
        )
        conn.commit()
        return {"status": "success", "message": f"Đã đánh dấu thông báo #{nid} đã đọc."}
    finally:
        conn.close()
