"""
app/services/telegram_service.py — Dịch vụ Bắn Thông Báo & Cảnh Báo Tức Thời Qua Telegram Bot API
Hỗ trợ:
1. Cảnh báo an ninh tức thời: Phát hiện gian lận sinh trắc học (ảnh/màn hình), người lạ.
2. Báo cáo chuyên cần tự động đúng 07:15 sáng: Bắn danh sách vắng / đi muộn tới GVCN & BGH.
3. Hoạt động độc lập không phụ thuộc giấy phép Zalo OA, cấu hình qua biến môi trường hoặc cấu hình trường.
"""
import os
import json
import logging
import urllib.request
import urllib.parse
from datetime import datetime
from typing import Optional, Dict, Any, List

from app.config import DB_PATH
from app.database import get_db

log = logging.getLogger("stem.telegram")

# Biến môi trường hệ thống
DEFAULT_TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
DEFAULT_TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")


class TelegramNotificationService:
    @classmethod
    def get_school_bot_config(cls, school_id: int) -> Dict[str, str]:
        """Lấy token và chat_id từ rules_config của trường học hoặc biến môi trường."""
        token = DEFAULT_TELEGRAM_TOKEN
        chat_id = DEFAULT_TELEGRAM_CHAT_ID

        conn = get_db()
        try:
            row = conn.execute("SELECT rules_config FROM schools WHERE id=?", (school_id,)).fetchone()
            if row and row["rules_config"]:
                cfg = json.loads(row["rules_config"])
                t_cfg = cfg.get("telegram", {})
                if t_cfg.get("bot_token"):
                    token = t_cfg.get("bot_token")
                if t_cfg.get("chat_id"):
                    chat_id = t_cfg.get("chat_id")
        except Exception:
            pass
        finally:
            conn.close()

        return {"bot_token": token.strip(), "chat_id": str(chat_id).strip()}

    @classmethod
    def send_message(cls, message: str, bot_token: Optional[str] = None, chat_id: Optional[str] = None) -> bool:
        """Gửi tin nhắn Telegram văn bản định dạng HTML."""
        token = (bot_token or DEFAULT_TELEGRAM_TOKEN).strip()
        cid = (chat_id or DEFAULT_TELEGRAM_CHAT_ID).strip()

        if not token or not cid:
            log.info(f"[TELEGRAM] Chưa cấu hình TELEGRAM_BOT_TOKEN hoặc TELEGRAM_CHAT_ID. Bỏ qua gửi thực tế. Nội dung:\n{message}")
            return False

        url = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = {
            "chat_id": cid,
            "text": message,
            "parse_mode": "HTML",
            "disable_web_page_preview": True
        }

        try:
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(url, data=data, method="POST")
            req.add_header("Content-Type", "application/json")
            with urllib.request.urlopen(req, timeout=5) as resp:
                if resp.status == 200:
                    log.info("[TELEGRAM] Đã gửi thông báo Telegram thành công.")
                    return True
        except Exception as e:
            log.warning(f"[TELEGRAM] Lỗi gửi tin nhắn Telegram: {e}")
        return False

    @classmethod
    def send_security_alert(cls, school_id: int, alert_type: str, title: str, details: str, proof_url: Optional[str] = None) -> bool:
        """Bắn cảnh báo đỏ tức thì khi phát hiện gian lận ảnh/video hoặc người lạ."""
        cfg = cls.get_school_bot_config(school_id)
        now_str = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

        msg = (
            f"<b>🚨 CẢNH BÁO AN NINH CỔNG TRƯỜNG #{school_id}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━\n"
            f"📌 <b>Loại sự cố:</b> {title}\n"
            f"🕒 <b>Thời gian:</b> {now_str}\n"
            f"📝 <b>Chi tiết:</b> {details}\n"
        )
        if proof_url:
            msg += f"🔗 <b>Ảnh minh chứng:</b> {proof_url}\n"
        msg += "━━━━━━━━━━━━━━━━━━━\n<i>Hệ thống Điểm Danh Thông Minh EduSAMS Edge AI</i>"

        return cls.send_message(msg, bot_token=cfg["bot_token"], chat_id=cfg["chat_id"])

    @classmethod
    def send_morning_attendance_summary(cls, school_id: int, date: Optional[str] = None) -> Dict[str, Any]:
        """
        Tổng hợp danh sách học sinh vắng mặt, học sinh đi muộn lúc 07:15
        và bắn thông báo tự động tới Ban Giám Hiệu & Giáo viên Chủ Nhiệm.
        """
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")

        cfg = cls.get_school_bot_config(school_id)

        conn = get_db()
        try:
            sch = conn.execute("SELECT name FROM schools WHERE id=?", (school_id,)).fetchone()
            school_name = sch["name"] if sch else f"Trường #{school_id}"

            # Danh sách học sinh chưa có mặt (Vắng mặt)
            absent_rows = conn.execute("""
                SELECT s.student_code, s.full_name, c.name as class_name
                FROM students s
                LEFT JOIN classes c ON s.class_id = c.id
                WHERE s.school_id=? AND s.is_deleted=0
                  AND s.id NOT IN (
                      SELECT student_id FROM attendance_logs
                      WHERE school_id=? AND date_only=? AND direction='IN'
                  )
                ORDER BY c.name, s.student_code
            """, (school_id, school_id, date)).fetchall()

            # Danh sách học sinh đi muộn
            late_rows = conn.execute("""
                SELECT s.student_code, s.full_name, c.name as class_name, a.timestamp
                FROM attendance_logs a
                JOIN students s ON a.student_id = s.id
                LEFT JOIN classes c ON s.class_id = c.id
                WHERE a.school_id=? AND a.date_only=? AND a.direction='IN' AND a.status='LATE'
                ORDER BY a.timestamp DESC
            """, (school_id, date)).fetchall()

            total_absent = len(absent_rows)
            total_late = len(late_rows)

            msg = (
                f"<b>📢 BÁO CÁO CHUYÊN CẦN BUỔI SÁNG — {school_name.upper()}</b>\n"
                f"📅 <b>Ngày:</b> {date} (Chốt lúc: {datetime.now().strftime('%H:%M')})\n"
                f"━━━━━━━━━━━━━━━━━━━\n"
                f"⚠️ <b>Học sinh đi muộn:</b> {total_late} bạn\n"
                f"❌ <b>Chưa có mặt / Vắng:</b> {total_absent} bạn\n"
                f"━━━━━━━━━━━━━━━━━━━\n"
            )

            if total_late > 0:
                msg += "<b>Danh sách đi muộn:</b>\n"
                for idx, r in enumerate(late_rows[:10], 1):
                    t_str = r["timestamp"][11:16] if len(r["timestamp"]) >= 16 else r["timestamp"]
                    msg += f" {idx}. {r['full_name']} ({r['class_name'] or '?'}) lúc {t_str}\n"
                if total_late > 10:
                    msg += f" <i>...và {total_late - 10} học sinh khác</i>\n"
                msg += "\n"

            if total_absent > 0:
                msg += "<b>Danh sách chưa đến trường:</b>\n"
                for idx, r in enumerate(absent_rows[:10], 1):
                    msg += f" {idx}. {r['full_name']} ({r['class_name'] or '?'}) - Mã: {r['student_code']}\n"
                if total_absent > 10:
                    msg += f" <i>...và {total_absent - 10} học sinh khác</i>\n"

            msg += "━━━━━━━━━━━━━━━━━━━\n<i>Xem chi tiết tại Web Dashboard EduSAMS</i>"

            sent = cls.send_message(msg, bot_token=cfg["bot_token"], chat_id=cfg["chat_id"])

            return {
                "success": True,
                "sent_telegram": sent,
                "school_id": school_id,
                "school_name": school_name,
                "date": date,
                "total_late": total_late,
                "total_absent": total_absent,
                "message_preview": msg
            }
        finally:
            conn.close()
