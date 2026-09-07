"""
app/services/report_service.py — Async Report Generator
Xuat bao cao Excel/CSV chuyen can — chay background, khong block API.
"""
import csv
import io
import logging
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from app.database import get_db
from app.config import UPLOAD_DIR

log = logging.getLogger("stem.report")


async def generate_attendance_csv(
    school_id: int,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> str:
    """
    Xuat bao cao chuyen can CSV theo khoang ngay.
    Tra ve duong dan tuong doi file CSV de tai ve.
    """
    if not date_from:
        date_from = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
    if not date_to:
        date_to = datetime.now().strftime("%Y-%m-%d")

    conn = get_db()
    try:
        rows = conn.execute("""
            SELECT a.date_only, a.timestamp, s.student_code, s.full_name,
                   c.name as class_name, a.status, a.check_type, a.uniform_status
            FROM attendance_logs a
            JOIN students s ON a.student_id = s.id
            LEFT JOIN classes c ON s.class_id = c.id
            WHERE a.school_id=? AND a.date_only BETWEEN ? AND ?
            ORDER BY a.date_only DESC, s.student_code
        """, (school_id, date_from, date_to)).fetchall()
    finally:
        conn.close()

    # Write CSV to uploads directory
    reports_dir = UPLOAD_DIR / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    filename = f"attendance_{school_id}_{date_from}_{date_to}_{datetime.now().strftime('%H%M%S')}.csv"
    filepath = reports_dir / filename

    with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["Ngay", "Thoi Gian", "Ma HS", "Ho Ten", "Lop", "Trang Thai", "Loai", "Trang Phuc"])
        for r in rows:
            writer.writerow([r["date_only"], r["timestamp"], r["student_code"],
                             r["full_name"], r["class_name"] or "",
                             r["status"], r["check_type"], r["uniform_status"]])

    log.info(f"[REPORT] Da xuat bao cao {len(rows)} dong -> {filename}")
    return f"/uploads/reports/{filename}"
