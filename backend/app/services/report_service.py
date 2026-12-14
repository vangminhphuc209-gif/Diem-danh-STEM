"""
app/services/report_service.py — Async Report Generator
Xuat bao cao Excel/CSV chuyen can — chay background, khong block API.
"""
import csv
import io
import logging
import os
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Iterable, Optional

from app.database import get_db
from app.config import UPLOAD_DIR
from app.core.crypto import ensure_private_dir, harden_permissions

log = logging.getLogger("stem.report")

_FORMULA_DANGEROUS_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
_PLAIN_NUMBER_RE = re.compile(r"^[+-]?\d+(?:[.,]\d+)?%?$")


def sanitize_csv_cell(value: Any) -> Any:
    """
    Chống lỗ hổng CSV Formula Injection (OWASP CSV Injection):
    Nếu chuỗi dữ liệu người dùng bắt đầu bằng '=', '+', '-', '@', tab hoặc CR
    (và không phải là số âm thuần túy như '-5'), thêm dấu nháy đơn `'` phía trước
    để Excel / Google Sheets / LibreOffice không thực thi công thức độc hại.
    """
    if value is None or isinstance(value, (int, float)):
        return value
    s = str(value)
    if s and s.startswith(_FORMULA_DANGEROUS_PREFIXES) and not _PLAIN_NUMBER_RE.match(s):
        return f"'{s}"
    return s


def sanitize_csv_row(row: Iterable[Any]) -> list[Any]:
    return [sanitize_csv_cell(cell) for cell in row]


async def generate_attendance_csv(
    school_id: int,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    time_from: Optional[str] = None,
    time_to: Optional[str] = None,
    time_mode: Optional[str] = "daily",
    class_id: Optional[int] = None,
    status: Optional[str] = None,
    uniform_status: Optional[str] = None,
) -> str:
    """
    Xuat bao cao chuyen can CSV theo khoang ngay, khung gio va bo loc chi tiet.
    Tra ve duong dan tuong doi file CSV de tai ve.
    """
    if not date_from:
        date_from = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
    if not date_to:
        date_to = datetime.now().strftime("%Y-%m-%d")

    conn = get_db()
    try:
        sql = """
            SELECT a.date_only, a.timestamp, s.student_code, s.full_name,
                   c.name as class_name, a.status, a.check_type, a.uniform_status,
                   a.violation_details
            FROM attendance_logs a
            JOIN students s ON a.student_id = s.id
            LEFT JOIN classes c ON s.class_id = c.id
            WHERE a.school_id=? AND a.date_only BETWEEN ? AND ?
        """
        params = [school_id, date_from, date_to]

        if time_mode == "continuous" and date_from and date_to:
            tf = f"{time_from or '00:00'}:00"
            tt = f"{time_to or '23:59'}:59"
            sql += " AND replace(a.timestamp, ' ', 'T') >= ? AND replace(a.timestamp, ' ', 'T') <= ?"
            params += [f"{date_from}T{tf}", f"{date_to}T{tt}"]
        else:
            if time_from:
                sql += " AND strftime('%H:%M', replace(a.timestamp, ' ', 'T')) >= ?"
                params.append(time_from)
            if time_to:
                sql += " AND strftime('%H:%M', replace(a.timestamp, ' ', 'T')) <= ?"
                params.append(time_to)

        if class_id:
            sql += " AND s.class_id=?"
            params.append(class_id)
        if status:
            sql += " AND a.status=?"
            params.append(status)
        if uniform_status:
            sql += " AND a.uniform_status=?"
            params.append(uniform_status)

        sql += " ORDER BY a.date_only DESC, a.timestamp DESC, s.student_code"
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.close()

    # Write CSV to uploads directory with 0700/0600 permissions
    reports_dir = ensure_private_dir(UPLOAD_DIR / "reports")

    filename = f"attendance_{school_id}_{date_from}_{date_to}_{datetime.now().strftime('%H%M%S')}.csv"
    filepath = reports_dir / filename

    status_map = {
        "ON_TIME": "Đúng Giờ",
        "LATE": "Đi Trễ",
        "ABSENT": "Vắng Không Phép",
        "EXCUSED": "Nghỉ Có Phép"
    }
    uniform_map = {
        "OK": "Chuẩn Đồng Phục",
        "VIOLATION": "Vi Phạm Đồng Phục",
        "UNKNOWN": "Chưa Xác Định"
    }

    with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["Ngày", "Thời Gian", "Mã HS", "Họ Và Tên", "Lớp", "Trạng Thái", "Phương Thức", "Đồng Phục", "Ghi Chú"])
        for r in rows:
            st = status_map.get(r["status"], r["status"] or "")
            uf = uniform_map.get(r["uniform_status"], r["uniform_status"] or "")
            note = r["violation_details"] or ""
            writer.writerow(sanitize_csv_row([
                r["date_only"], r["timestamp"], r["student_code"],
                r["full_name"], r["class_name"] or "",
                st, r["check_type"], uf, note
            ]))
    harden_permissions(filepath, is_dir=False)

    log.info(f"[REPORT] Da xuat bao cao {len(rows)} dong -> {filename}")
    return f"/uploads/reports/{filename}"


async def generate_vnedu_smas_csv(
    school_id: int,
    date: Optional[str] = None,
    class_id: Optional[int] = None,
) -> str:
    """
    Xuất báo cáo điểm danh chuyên cần theo biểu mẫu chuẩn vnEdu (VNPT) & SMAS (Viettel).
    Tự động tổng hợp Giờ vào (Check-in), Giờ về (Check-out), Tình trạng đồng phục,
    và Phân loại Chuyên cần (Có mặt, Đi trễ, Nghỉ có phép, Nghỉ không phép).
    """
    if not date:
        date = datetime.now().strftime("%Y-%m-%d")

    conn = get_db()
    try:
        # Lấy tên trường học
        sch = conn.execute("SELECT name, academic_year FROM schools WHERE id=?", (school_id,)).fetchone()
        school_name = sch["name"] if sch else f"Trường #{school_id}"
        academic_year = sch["academic_year"] if sch else "2025-2026"

        # Lấy danh sách học sinh theo lớp hoặc toàn trường
        stu_sql = """
            SELECT s.id, s.student_code, s.full_name, s.dob, s.gender,
                   c.name as class_name, c.id as class_id
            FROM students s
            LEFT JOIN classes c ON s.class_id = c.id
            WHERE s.school_id=? AND s.is_deleted=0
        """
        stu_params = [school_id]
        if class_id:
            stu_sql += " AND s.class_id=?"
            stu_params.append(class_id)
        stu_sql += " ORDER BY c.name, s.student_code"
        students = conn.execute(stu_sql, stu_params).fetchall()

        # Lấy toàn bộ nhật ký điểm danh trong ngày
        att_sql = """
            SELECT student_id, direction, timestamp, status, uniform_status,
                   violation_details
            FROM attendance_logs
            WHERE school_id=? AND date_only=?
            ORDER BY timestamp ASC
        """
        att_logs = conn.execute(att_sql, (school_id, date)).fetchall()

        # Gom nhóm logs theo student_id
        student_att = {}
        for log_row in att_logs:
            sid = log_row["student_id"]
            if sid not in student_att:
                student_att[sid] = {
                    "in_time": None,
                    "out_time": None,
                    "status": "ON_TIME",
                    "uniform_status": "OK",
                    "violations": [],
                    "total_points_deducted": 0
                }
            cur = student_att[sid]
            dir_type = (log_row["direction"] or "IN").upper()
            ts_str = str(log_row["timestamp"] or "")
            time_part = ts_str[11:16] if len(ts_str) >= 16 else ts_str
            if dir_type == "IN":
                if not cur["in_time"]:
                    cur["in_time"] = time_part
                    cur["status"] = log_row["status"] or "ON_TIME"
            elif dir_type == "OUT":
                cur["out_time"] = time_part

            if log_row["uniform_status"] in ("VIOLATION", "FAIL"):
                cur["uniform_status"] = "VIOLATION"
            if log_row["violation_details"]:
                cur["violations"].append(log_row["violation_details"])

        # Lấy danh sách đơn xin nghỉ phép đã được duyệt trong ngày
        leave_sql = """
            SELECT student_id, reason FROM leave_requests
            WHERE school_id=? AND status='APPROVED' AND ? BETWEEN start_date AND end_date
        """
        approved_leaves = {row["student_id"]: row["reason"] for row in conn.execute(leave_sql, (school_id, date)).fetchall()}

    finally:
        conn.close()

    # Chuẩn bị file CSV với UTF-8 with BOM và quyền 0700/0600
    reports_dir = ensure_private_dir(UPLOAD_DIR / "reports")
    class_label = f"Lop_{class_id}" if class_id else "ToanTruong"
    filename = f"vnEdu_SMAS_{school_id}_{class_label}_{date}_{datetime.now().strftime('%H%M%S')}.csv"
    filepath = reports_dir / filename

    with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        # Header chuẩn Bộ GD&ĐT / vnEdu
        writer.writerow(sanitize_csv_row([f"BÁO CÁO ĐIỂM DANH CHUYÊN CẦN HỌC SINH — {school_name.upper()}"]))
        writer.writerow(sanitize_csv_row([f"Ngày điểm danh: {date}", f"Năm học: {academic_year}", f"Thời gian xuất: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"]))
        writer.writerow([])
        writer.writerow([
            "STT",
            "Mã Học Sinh",
            "Họ và Tên",
            "Lớp",
            "Ngày Sinh",
            "Giới Tính",
            "Giờ Đến (Vào)",
            "Giờ Về (Ra)",
            "Trạng Thái Chuyên Cần",
            "Đồng Phục & Nề Nếp",
            "Điểm Trừ",
            "Ghi Chú Chi Tiết"
        ])

        total_students = len(students)
        count_present = 0
        count_late = 0
        count_excused = 0
        count_unexcused = 0
        count_uniform_fail = 0

        for idx, s in enumerate(students, 1):
            sid = s["id"]
            att = student_att.get(sid)
            has_leave = sid in approved_leaves

            in_time = att["in_time"] if att and att["in_time"] else ""
            out_time = att["out_time"] if att and att["out_time"] else ""

            if att and att["in_time"]:
                if att["status"] == "LATE":
                    status_text = "Đi muộn"
                    count_late += 1
                else:
                    status_text = "Đi học (Đúng giờ)"
                    count_present += 1
            elif has_leave:
                status_text = "Nghỉ có phép"
                count_excused += 1
            else:
                status_text = "Vắng không phép"
                count_unexcused += 1

            if att and att["uniform_status"] == "VIOLATION":
                uniform_text = "Vi phạm đồng phục"
                count_uniform_fail += 1
            elif att and att["in_time"]:
                uniform_text = "Đúng quy định"
            else:
                uniform_text = "—"

            pts_deducted = att["total_points_deducted"] if att else 0
            notes = []
            if has_leave:
                notes.append(f"Đơn phép: {approved_leaves[sid]}")
            if att and att["violations"]:
                notes.extend(att["violations"])
            notes_str = "; ".join(notes) if notes else ""

            writer.writerow(sanitize_csv_row([
                idx,
                s["student_code"] or "",
                s["full_name"] or "",
                s["class_name"] or "",
                s["dob"] or "",
                s["gender"] or "",
                in_time,
                out_time,
                status_text,
                uniform_text,
                f"-{pts_deducted}" if pts_deducted > 0 else "0",
                notes_str
            ]))

        # Summary footer
        writer.writerow([])
        writer.writerow(["--- TỔNG HỢP CHUYÊN CẦN NGÀY ---"])
        writer.writerow(["Tổng sĩ số học sinh:", total_students])
        writer.writerow(["Có mặt đúng giờ:", count_present])
        writer.writerow(["Đi muộn:", count_late])
        writer.writerow(["Nghỉ có phép:", count_excused])
        writer.writerow(["Vắng không phép:", count_unexcused])
        writer.writerow(["Vi phạm đồng phục:", count_uniform_fail])
        rate = round(((count_present + count_late) / total_students * 100), 1) if total_students > 0 else 0
        writer.writerow(["Tỷ lệ chuyên cần:", f"{rate}%"])
    harden_permissions(filepath, is_dir=False)

    log.info(f"[REPORT] Đã xuất báo cáo vnEdu/SMAS cho trường #{school_id} ({len(students)} học sinh) -> {filename}")
    return f"/uploads/reports/{filename}"
