"""
================================================================
  CLOUD_SERVER.PY — Điểm Danh STEM Pro  v1.0
  FastAPI + Uvicorn + WebSocket Broadcast
================================================================

Kiến trúc:
  ┌────────────────────────────────────────────────────────┐
  │   Raspberry Pi 4 Edge Client (main.py)                 │
  │   POST /api/v1/attendance  ───►  cloud_server.py       │
  │   POST /api/v1/violation   ───►  (FastAPI + Uvicorn)   │
  └────────────────────────────────────────────────────────┘
          │  WebSocket /ws/live  (broadcast)
          ▼
  ┌────────────────────────────────────────────────────────┐
  │   PWA Clients (Chrome / Safari / Edge)                 │
  │   Nhận sự kiện real-time: log, violation, stats        │
  └────────────────────────────────────────────────────────┘
          │  Async Background Worker
          ▼
  ┌────────────────────────────────────────────────────────┐
  │   SQLite  data/database.db     (local buffer)          │
  │   Google Sheets                (cloud sync)            │
  └────────────────────────────────────────────────────────┘

Khởi động:
    uvicorn cloud_server:app --host 0.0.0.0 --port 8000 --reload
    # hoặc chạy trực tiếp:
    python cloud_server.py

Endpoints:
    GET  /                       → PWA Dashboard (static/index.html)
    GET  /static/<file>          → Static assets (JS / CSS / manifest)
    GET  /violations/<file>      → Ảnh vi phạm từ data/violations/
    WS   /ws/live                → WebSocket broadcast real-time
    POST /api/v1/attendance      → Tiếp nhận sự kiện điểm danh từ Pi
    POST /api/v1/violation       → Tiếp nhận ảnh + metadata vi phạm
    GET  /api/v1/stats           → Thống kê sĩ số hôm nay
    GET  /api/v1/students        → Danh sách học sinh
    GET  /api/v1/logs            → 30 lượt điểm danh gần nhất
    GET  /api/v1/violations      → 20 vi phạm gần nhất
    GET  /health                 → Health check + server info
================================================================
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import os
import re
import shutil
import sqlite3
import time
import traceback
import uuid
from contextlib import asynccontextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

import aiosqlite
import uvicorn
from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

# ──────────────────────────────────────────────────────────────
#  LOGGING
# ──────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("cloud_server")

# ──────────────────────────────────────────────────────────────
#  PATHS
# ──────────────────────────────────────────────────────────────
BASE_DIR       = Path(__file__).resolve().parent
STATIC_DIR     = BASE_DIR / "static"
DATA_DIR       = BASE_DIR / "data"
VIOLATIONS_DIR = DATA_DIR / "violations"
STUFACE_DIR    = DATA_DIR / "stuface"
DB_PATH        = DATA_DIR / "database.db"

# Tạo thư mục nếu chưa tồn tại
DATA_DIR.mkdir(exist_ok=True)
VIOLATIONS_DIR.mkdir(exist_ok=True)
STUFACE_DIR.mkdir(exist_ok=True)
STATIC_DIR.mkdir(exist_ok=True)

# ──────────────────────────────────────────────────────────────
#  CONFIG (đọc từ biến môi trường — dễ deploy lên cloud)
# ──────────────────────────────────────────────────────────────
SERVER_HOST    = os.getenv("STEM_HOST",     "0.0.0.0")
SERVER_PORT    = int(os.getenv("STEM_PORT", "8000"))
API_SECRET_KEY = os.getenv("STEM_API_KEY",  "")      # "" = không yêu cầu auth
SHEETS_ENABLE  = os.getenv("STEM_SHEETS",   "0") == "1"
CREDENTIALS_FILE = os.getenv("STEM_CREDENTIALS_FILE", "")
SPREADSHEET_ID = os.getenv("STEM_SPREADSHEET_ID",
                            "1CLE7GcJNAiJe1irURuCWzq9WaSPZJPLaoufW9lXythU")
WS_PING_INTERVAL = int(os.getenv("STEM_WS_PING", "20"))   # giây

# ──────────────────────────────────────────────────────────────
#  PYDANTIC MODELS — Request / Response Schemas
# ──────────────────────────────────────────────────────────────

class AttendanceEvent(BaseModel):
    """Payload từ Pi 4 Edge Client khi học sinh điểm danh."""
    ma_hs:      str = Field(..., min_length=1, max_length=20,  description="Mã học sinh")
    ho_ten:     str = Field(..., min_length=1, max_length=100, description="Họ tên học sinh")
    trang_thai: str = Field(..., description="'Vao' hoặc 'Ra'")
    thoi_gian:  Optional[str] = Field(None, description="dd/mm/yyyy HH:MM:SS — để trống = server tự sinh")
    lop:        Optional[str] = Field(None, description="Lớp học")
    device_id:  Optional[str] = Field(None, description="ID thiết bị Pi gửi lên")

    @field_validator("trang_thai")
    @classmethod
    def validate_trang_thai(cls, v: str) -> str:
        if v not in ("Vao", "Ra"):
            raise ValueError("trang_thai phải là 'Vao' hoặc 'Ra'")
        return v

    @field_validator("thoi_gian", mode="before")
    @classmethod
    def default_thoi_gian(cls, v):
        return v or datetime.now().strftime("%d/%m/%Y %H:%M:%S")


class ViolationEvent(BaseModel):
    """Payload metadata vi phạm từ Pi (ảnh upload riêng qua multipart)."""
    ma_hs:     str = Field(..., description="Mã học sinh (hoặc 'STRANGER')")
    ho_ten:    str = Field(..., description="Họ tên (hoặc 'Người Lạ')")
    mo_ta:     str = Field(..., description="Mô tả vi phạm")
    thoi_gian: Optional[str] = Field(None)
    device_id: Optional[str] = Field(None)

    @field_validator("thoi_gian", mode="before")
    @classmethod
    def default_thoi_gian(cls, v):
        return v or datetime.now().strftime("%d/%m/%Y %H:%M:%S")


class StatsResponse(BaseModel):
    date:             str
    total_students:   int
    present:          int
    absent:           int
    violation_count:  int
    mot_tracks:       int
    attendance_rate:  float
    generated_at:     str


class StudentRecord(BaseModel):
    ma_hs:         str
    ho_ten:        str
    lop:           Optional[str] = None
    ngay_sinh:     Optional[str] = None
    sdt_phu_huynh: Optional[str] = None
    ten_phu_huynh: Optional[str] = None
    photo_url:     Optional[str] = None
    status:        Optional[str] = "APPROVED"


class ClassCreate(BaseModel):
    name:         str
    grade:        Optional[str] = ""
    teacher_name: Optional[str] = ""


class ParentLinkRequest(BaseModel):
    ma_hs:        str
    parent_name:  str
    parent_phone: str


class DisputeCreate(BaseModel):
    attendance_log_id: Optional[int] = None
    ma_hs:             str
    ho_ten:            Optional[str] = ""
    lop:               Optional[str] = ""
    reason:            str
    proof_image_url:   Optional[str] = None


class LeaveRequestCreate(BaseModel):
    ma_hs:        str
    ho_ten:       Optional[str] = ""
    lop:          Optional[str] = ""
    parent_name:  str
    parent_phone: str
    start_date:   str
    end_date:     Optional[str] = None
    reason:       str


# ──────────────────────────────────────────────────────────────
#  WEBSOCKET CONNECTION MANAGER
# ──────────────────────────────────────────────────────────────

class WebSocketManager:
    """
    Quản lý toàn bộ kết nối WebSocket /ws/live.
    Thread-safe thông qua asyncio.Lock.
    Tự động xóa client ngắt kết nối.
    """

    def __init__(self) -> None:
        self._clients: Dict[str, WebSocket] = {}   # id → WebSocket
        self._lock = asyncio.Lock()
        self.total_connected = 0
        self.total_messages  = 0

    async def connect(self, ws: WebSocket) -> str:
        await ws.accept()
        cid = str(uuid.uuid4())[:8]
        async with self._lock:
            self._clients[cid] = ws
            self.total_connected += 1
        log.info(f"[WS] Client {cid} kết nối — tổng: {len(self._clients)}")
        # Gửi welcome frame
        await self._send_one(cid, ws, {
            "event":   "connected",
            "client_id": cid,
            "server_time": datetime.now().isoformat(),
            "message": "Kết nối WebSocket thành công — Điểm Danh STEM Pro",
        })
        return cid

    async def disconnect(self, cid: str) -> None:
        async with self._lock:
            self._clients.pop(cid, None)
        log.info(f"[WS] Client {cid} ngắt kết nối — còn lại: {len(self._clients)}")

    async def broadcast(self, payload: Dict[str, Any]) -> int:
        """
        Gửi JSON payload đến TẤT CẢ clients đang kết nối.
        Trả về số lượng client nhận thành công.
        """
        if not self._clients:
            return 0

        text    = json.dumps(payload, ensure_ascii=False)
        dead    : List[str] = []
        success = 0

        async with self._lock:
            items = list(self._clients.items())

        for cid, ws in items:
            ok = await self._send_one(cid, ws, None, text=text)
            if ok:
                success += 1
            else:
                dead.append(cid)

        # Dọn dẹp dead connections
        if dead:
            async with self._lock:
                for cid in dead:
                    self._clients.pop(cid, None)

        self.total_messages += 1
        return success

    async def _send_one(
        self,
        cid: str,
        ws: WebSocket,
        payload: Optional[Dict],
        text: Optional[str] = None,
    ) -> bool:
        try:
            await ws.send_text(text or json.dumps(payload, ensure_ascii=False))
            return True
        except Exception:
            log.debug(f"[WS] Không gửi được đến client {cid}")
            return False

    @property
    def client_count(self) -> int:
        return len(self._clients)


ws_manager = WebSocketManager()

# ──────────────────────────────────────────────────────────────
#  ASYNC BACKGROUND WORKER — I/O Queue
# ──────────────────────────────────────────────────────────────

class AsyncIOWorker:
    """
    Hàng đợi bất đồng bộ xử lý toàn bộ I/O nặng (SQLite + Google Sheets)
    trong background — KHÔNG block event loop của FastAPI.

    Luồng xử lý:
        POST endpoint → put_task() → asyncio.Queue
            → _worker coroutine → SQLite write
                               → Google Sheets write (nếu bật)
    """

    def __init__(self) -> None:
        self._queue:   asyncio.Queue = asyncio.Queue(maxsize=500)
        self._running: bool          = False
        self._task:    Optional[asyncio.Task] = None

        # Google Sheets handles (None nếu chưa khởi tạo)
        self._sheet_log: Any = None
        self._sheet_vio: Any = None
        self._sheet_sum: Any = None

        # Stats
        self.processed   = 0
        self.failed      = 0
        self.queue_size  = 0

    # ── Khởi động / Dừng ────────────────────────────────────

    async def start(self) -> None:
        self._running = True
        self._task = asyncio.create_task(self._worker_loop(), name="io_worker")
        log.info("[Worker] Async I/O Worker đã khởi động.")

        if SHEETS_ENABLE:
            await asyncio.get_event_loop().run_in_executor(None, self._init_sheets)

    async def stop(self) -> None:
        self._running = False
        if self._task:
            # Chờ queue rỗng tối đa 5 giây
            try:
                await asyncio.wait_for(self._queue.join(), timeout=5.0)
            except asyncio.TimeoutError:
                log.warning("[Worker] Timeout chờ queue — force shutdown.")
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        log.info("[Worker] Async I/O Worker đã dừng an toàn.")

    # ── Google Sheets init (chạy trong thread pool) ──────────

    def _init_sheets(self) -> None:
        if not CREDENTIALS_FILE or not os.path.isfile(CREDENTIALS_FILE):
            log.warning("[Sheets] Không tìm thấy credentials file — bỏ qua Google Sheets.")
            return
        try:
            import gspread
            from oauth2client.service_account import ServiceAccountCredentials

            scope  = [
                "https://spreadsheets.google.com/feeds",
                "https://www.googleapis.com/auth/drive",
            ]
            creds  = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE, scope)
            client = gspread.authorize(creds)
            ss     = client.open_by_key(SPREADSHEET_ID)

            self._sheet_log = ss.worksheet("Log")
            self._sheet_vio = ss.worksheet("PhamLoi")
            self._sheet_sum = ss.worksheet("TongKet")
            log.info("[Sheets] Kết nối Google Sheets thành công.")
        except Exception as e:
            log.error(f"[Sheets] Lỗi kết nối Google Sheets: {e}")

    # ── Worker loop ──────────────────────────────────────────

    async def _worker_loop(self) -> None:
        while self._running:
            try:
                task = await asyncio.wait_for(self._queue.get(), timeout=1.0)
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break

            try:
                await self._dispatch(task)
                self.processed += 1
            except Exception as e:
                self.failed += 1
                log.error(f"[Worker] Lỗi task '{task.get('type')}': {e}")
            finally:
                self._queue.task_done()
                self.queue_size = self._queue.qsize()

    async def _dispatch(self, task: Dict[str, Any]) -> None:
        t = task.get("type")
        d = task.get("data")

        if t == "LOG_ATTENDANCE":
            await self._write_attendance(d)
        elif t == "LOG_VIOLATION":
            await self._write_violation(d)
        elif t == "WRITE_SUMMARY":
            await self._write_summary(d)
        elif t == "SYNC_OFFLINE":
            await asyncio.get_event_loop().run_in_executor(None, self._sync_offline)
        else:
            log.warning(f"[Worker] Task không xác định: {t}")

    # ── SQLite writers (dùng aiosqlite async) ────────────────

    async def _write_attendance(self, data: Dict[str, Any]) -> None:
        thoi_gian  = data["thoi_gian"]
        ma_hs      = data["ma_hs"]
        ho_ten     = data["ho_ten"]
        trang_thai = data["trang_thai"]
        synced     = 0

        # 1. Thử ghi Google Sheets trước
        if self._sheet_log:
            try:
                await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: self._sheet_log.append_row(
                        [thoi_gian, ma_hs, ho_ten, trang_thai],
                        value_input_option="RAW",
                    ),
                )
                synced = 1
                log.info(f"[Sheets] Ghi log: {ma_hs} {trang_thai}")
            except Exception as e:
                log.warning(f"[Sheets] Lỗi ghi log: {e} — lưu offline.")

        # 2. Ghi SQLite (luôn luôn)
        async with aiosqlite.connect(str(DB_PATH)) as db:
            await db.execute(
                "INSERT INTO offline_log (thoi_gian, ma_hs, ho_ten, trang_thai, synced)"
                " VALUES (?, ?, ?, ?, ?)",
                (thoi_gian, ma_hs, ho_ten, trang_thai, synced),
            )
            await db.commit()
        log.debug(f"[SQLite] Ghi offline_log: {ma_hs}")

    async def _write_violation(self, data: Dict[str, Any]) -> None:
        thoi_gian = data["thoi_gian"]
        ma_hs     = data["ma_hs"]
        ho_ten    = data["ho_ten"]
        mo_ta     = data["mo_ta"]
        ten_file  = data.get("ten_file", "")
        duong_dan = data.get("duong_dan", "")
        synced    = 0

        # 1. Google Sheets
        if self._sheet_vio:
            try:
                await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: self._sheet_vio.append_row(
                        [thoi_gian, ma_hs, ho_ten, mo_ta, ten_file, duong_dan],
                        value_input_option="RAW",
                    ),
                )
                synced = 1
                log.info(f"[Sheets] Ghi vi phạm: {ma_hs} — {mo_ta}")
            except Exception as e:
                log.warning(f"[Sheets] Lỗi ghi vi phạm: {e}")

        # 2. SQLite
        async with aiosqlite.connect(str(DB_PATH)) as db:
            await db.execute(
                "INSERT INTO offline_violation"
                " (thoi_gian, ma_hs, ho_ten, mo_ta, ten_file, duong_dan, synced)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (thoi_gian, ma_hs, ho_ten, mo_ta, ten_file, duong_dan, synced),
            )
            await db.commit()
        log.debug(f"[SQLite] Ghi offline_violation: {ma_hs}")

    async def _write_summary(self, data: Dict[str, Any]) -> None:
        if not self._sheet_sum:
            return
        row = [
            data.get("ngay"),
            data.get("tong_hs", 0),
            data.get("co_mat",  0),
            data.get("vang_mat", 0),
            data.get("vi_pham", 0),
            data.get("gio_bat_dau", ""),
            data.get("gio_ket_thuc", ""),
        ]
        try:
            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self._sheet_sum.append_row(row, value_input_option="RAW"),
            )
            log.info(f"[Sheets] Ghi TongKet ngày {data.get('ngay')}")
        except Exception as e:
            log.error(f"[Sheets] Lỗi ghi TongKet: {e}")

    def _sync_offline(self) -> None:
        """Đồng bộ offline_log chưa sync lên Sheets (chạy trong thread pool)."""
        if not self._sheet_log:
            return
        try:
            conn = sqlite3.connect(str(DB_PATH), timeout=10)
            rows = conn.execute(
                "SELECT id, thoi_gian, ma_hs, ho_ten, trang_thai"
                " FROM offline_log WHERE synced=0 ORDER BY id LIMIT 50"
            ).fetchall()
            if rows:
                self._sheet_log.append_rows(
                    [[r[1], r[2], r[3], r[4]] for r in rows],
                    value_input_option="RAW",
                )
                ids = [r[0] for r in rows]
                conn.execute(
                    f"UPDATE offline_log SET synced=1 WHERE id IN ({','.join('?'*len(ids))})",
                    ids,
                )
                conn.commit()
                log.info(f"[Sync] Đã đồng bộ {len(rows)} log lên Sheets.")

            vrows = conn.execute(
                "SELECT id, thoi_gian, ma_hs, ho_ten, mo_ta, ten_file, duong_dan"
                " FROM offline_violation WHERE synced=0 LIMIT 20"
            ).fetchall()
            if vrows and self._sheet_vio:
                self._sheet_vio.append_rows(
                    [[r[1], r[2], r[3], r[4], r[5], r[6]] for r in vrows],
                    value_input_option="RAW",
                )
                vids = [r[0] for r in vrows]
                conn.execute(
                    f"UPDATE offline_violation SET synced=1 WHERE id IN ({','.join('?'*len(vids))})",
                    vids,
                )
                conn.commit()
                log.info(f"[Sync] Đã đồng bộ {len(vrows)} vi phạm lên Sheets.")
            conn.close()
        except Exception as e:
            log.error(f"[Sync] Lỗi đồng bộ offline: {e}")

    # ── Public API ───────────────────────────────────────────

    async def put_task(self, task_type: str, data: Any = None) -> None:
        try:
            self._queue.put_nowait({"type": task_type, "data": data})
        except asyncio.QueueFull:
            log.error(f"[Worker] Queue đầy! Task {task_type} bị bỏ qua.")


io_worker = AsyncIOWorker()

# ──────────────────────────────────────────────────────────────
#  DATABASE HELPERS
# ──────────────────────────────────────────────────────────────

async def get_db() -> aiosqlite.Connection:
    """Dependency: trả về kết nối aiosqlite với row_factory."""
    db = await aiosqlite.connect(str(DB_PATH))
    db.row_factory = aiosqlite.Row
    try:
        yield db
    finally:
        await db.close()


async def ensure_schema() -> None:
    """Đảm bảo bảng cần thiết tồn tại khi server khởi động."""
    schema = """
    CREATE TABLE IF NOT EXISTS HocSinh (
        ma_hs          TEXT PRIMARY KEY,
        ho_ten         TEXT NOT NULL,
        lop            TEXT,
        ngay_sinh      TEXT,
        sdt_phu_huynh  TEXT,
        ten_phu_huynh  TEXT,
        photo_url      TEXT,
        status         TEXT DEFAULT 'APPROVED',
        face_embedding TEXT,
        tao_luc        TEXT DEFAULT (datetime('now','localtime'))
    );
    CREATE TABLE IF NOT EXISTS classes (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        name         TEXT UNIQUE NOT NULL,
        grade        TEXT,
        teacher_name TEXT,
        invite_code  TEXT,
        created_at   TEXT DEFAULT (datetime('now','localtime'))
    );
    CREATE TABLE IF NOT EXISTS disputes (
        id                INTEGER PRIMARY KEY AUTOINCREMENT,
        attendance_log_id INTEGER,
        ma_hs             TEXT NOT NULL,
        ho_ten            TEXT,
        lop               TEXT,
        level             TEXT DEFAULT 'LEVEL_1_TEACHER',
        reason            TEXT,
        proof_image_url   TEXT,
        status            TEXT DEFAULT 'PENDING',
        resolution_note   TEXT,
        resolver_name     TEXT,
        created_at        TEXT DEFAULT (datetime('now','localtime')),
        resolved_at       TEXT
    );
    CREATE TABLE IF NOT EXISTS leave_requests (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        ma_hs        TEXT NOT NULL,
        ho_ten       TEXT,
        lop          TEXT,
        parent_name  TEXT,
        parent_phone TEXT,
        start_date   TEXT,
        end_date     TEXT,
        reason       TEXT,
        status       TEXT DEFAULT 'PENDING',
        approved_by  TEXT,
        created_at   TEXT DEFAULT (datetime('now','localtime'))
    );
    CREATE TABLE IF NOT EXISTS offline_log (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        thoi_gian  TEXT,
        ma_hs      TEXT,
        ho_ten     TEXT,
        trang_thai TEXT,
        synced     INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS offline_violation (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        thoi_gian  TEXT,
        ma_hs      TEXT,
        ho_ten     TEXT,
        mo_ta      TEXT,
        ten_file   TEXT,
        duong_dan  TEXT,
        synced     INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS TongKet (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        ngay         TEXT UNIQUE,
        tong_hs      INTEGER DEFAULT 0,
        co_mat       INTEGER DEFAULT 0,
        vang_mat     INTEGER DEFAULT 0,
        vi_pham      INTEGER DEFAULT 0,
        gio_bat_dau  TEXT,
        gio_ket_thuc TEXT,
        ghi_chu      TEXT
    );
    CREATE INDEX IF NOT EXISTS idx_off_log_sync ON offline_log(synced);
    CREATE INDEX IF NOT EXISTS idx_vio_sync     ON offline_violation(synced);
    """
    async with aiosqlite.connect(str(DB_PATH)) as db:
        await db.executescript(schema)
        # Migrate columns for existing HocSinh table
        cols_to_add = [
            ("ngay_sinh", "TEXT"),
            ("sdt_phu_huynh", "TEXT"),
            ("ten_phu_huynh", "TEXT"),
            ("photo_url", "TEXT"),
            ("status", "TEXT DEFAULT 'APPROVED'"),
            ("face_embedding", "TEXT"),
        ]
        for col_name, col_type in cols_to_add:
            try:
                await db.execute(f"ALTER TABLE HocSinh ADD COLUMN {col_name} {col_type}")
            except Exception:
                pass

        # Seed default classes if none exist
        res = await (await db.execute("SELECT COUNT(*) AS c FROM classes")).fetchone()
        if res and res[0] == 0:
            default_classes = [
                ("10A1", "10", "Cô Nguyễn Mai Hương", "INV-10A1"),
                ("10A2", "10", "Thầy Trần Văn Bình", "INV-10A2"),
                ("10A3", "10", "Cô Lê Thu Hà", "INV-10A3"),
                ("11A1", "11", "Thầy Phạm Đức Minh", "INV-11A1"),
                ("11A2", "11", "Cô Hoàng Lan Anh", "INV-11A2"),
                ("12A1", "12", "Thầy Vũ Quốc Hùng", "INV-12A1"),
            ]
            for c_name, c_grade, c_teacher, c_inv in default_classes:
                await db.execute(
                    "INSERT OR IGNORE INTO classes (name, grade, teacher_name, invite_code) VALUES (?, ?, ?, ?)",
                    (c_name, c_grade, c_teacher, c_inv)
                )

        await db.commit()
    log.info("[DB] Schema kiểm tra / tạo xong.")


# ──────────────────────────────────────────────────────────────
#  BACKGROUND PERIODIC TASKS
# ──────────────────────────────────────────────────────────────

async def periodic_sync_task() -> None:
    """Mỗi 60 giây: trigger sync offline → Sheets nếu Sheets được bật."""
    while True:
        await asyncio.sleep(60)
        if SHEETS_ENABLE:
            await io_worker.put_task("SYNC_OFFLINE")
            log.debug("[Periodic] Triggered SYNC_OFFLINE")


async def periodic_ws_ping_task() -> None:
    """Gửi heartbeat đến tất cả WS clients mỗi WS_PING_INTERVAL giây."""
    while True:
        await asyncio.sleep(WS_PING_INTERVAL)
        if ws_manager.client_count > 0:
            await ws_manager.broadcast({
                "event":       "ping",
                "server_time": datetime.now().isoformat(),
                "clients":     ws_manager.client_count,
            })


async def periodic_stats_push_task() -> None:
    """Tự động push stats snapshot đến tất cả WS clients mỗi 30 giây."""
    while True:
        await asyncio.sleep(30)
        if ws_manager.client_count == 0:
            continue
        try:
            snapshot = await build_stats_snapshot()
            await ws_manager.broadcast({
                "event": "stats",
                "data":  snapshot,
            })
        except Exception as e:
            log.debug(f"[Periodic] Stats push error: {e}")


async def build_stats_snapshot() -> Dict[str, Any]:
    """Tính thống kê sĩ số hôm nay từ SQLite."""
    today = datetime.now().strftime("%d/%m/%Y")

    async with aiosqlite.connect(str(DB_PATH)) as db:
        db.row_factory = aiosqlite.Row

        # Tổng học sinh
        row = await (await db.execute("SELECT COUNT(*) AS n FROM HocSinh")).fetchone()
        total = row["n"] if row else 0

        # Logs hôm nay — tính present (odd = in)
        rows = await (await db.execute(
            "SELECT ma_hs, COUNT(*) AS cnt FROM offline_log"
            " WHERE thoi_gian LIKE ? GROUP BY ma_hs",
            (f"{today}%",),
        )).fetchall()

        present = sum(1 for r in rows if r["cnt"] % 2 == 1)
        mot     = len(rows)   # unique IDs đã quét hôm nay

        # Vi phạm
        v_row = await (await db.execute(
            "SELECT COUNT(*) AS n FROM offline_violation WHERE thoi_gian LIKE ?",
            (f"{today}%",),
        )).fetchone()
        violations = v_row["n"] if v_row else 0

    absent = max(0, total - present)
    rate   = round(present / total * 100, 1) if total else 0.0

    return {
        "date":            today,
        "total_students":  total,
        "present":         present,
        "absent":          absent,
        "violation_count": violations,
        "mot_tracks":      mot,
        "attendance_rate": rate,
        "generated_at":    datetime.now().isoformat(),
    }


# ──────────────────────────────────────────────────────────────
#  LIFESPAN (startup / shutdown)
# ──────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──
    log.info("=" * 60)
    log.info("  STEM CLOUD SERVER — FastAPI + Uvicorn  v1.0")
    log.info("=" * 60)
    log.info(f"  Static PWA  : {STATIC_DIR}")
    log.info(f"  Violations  : {VIOLATIONS_DIR}")
    log.info(f"  Database    : {DB_PATH}")
    log.info(f"  Sheets sync : {'ON' if SHEETS_ENABLE else 'OFF'}")
    log.info(f"  Listen      : {SERVER_HOST}:{SERVER_PORT}")

    await ensure_schema()
    await io_worker.start()

    # Spawn background tasks
    asyncio.create_task(periodic_sync_task(),       name="sync_task")
    asyncio.create_task(periodic_ws_ping_task(),    name="ws_ping")
    asyncio.create_task(periodic_stats_push_task(), name="stats_push")

    log.info("[Startup] Server sẵn sàng nhận kết nối.")
    yield

    # ── Shutdown ──
    log.info("[Shutdown] Đang dừng server...")
    await io_worker.stop()
    log.info("[Shutdown] Hoàn tất.")


# ──────────────────────────────────────────────────────────────
#  FASTAPI APP
# ──────────────────────────────────────────────────────────────

app = FastAPI(
    title        = "Điểm Danh STEM Pro — Cloud Server",
    description  = "FastAPI backend cho hệ thống điểm danh STEM: WebSocket real-time, REST API v1, PWA hosting.",
    version      = "1.0.0",
    docs_url     = "/docs",
    redoc_url    = "/redoc",
    lifespan     = lifespan,
)

# CORS — cho phép PWA từ bất kỳ origin (có thể siết lại khi deploy)
app.add_middleware(
    CORSMiddleware,
    allow_origins     = ["*"],
    allow_credentials = True,
    allow_methods     = ["*"],
    allow_headers     = ["*"],
)

# ── Static Files ─────────────────────────────────────────────
# Mount thư mục ảnh vi phạm tại /violations/
if VIOLATIONS_DIR.exists():
    app.mount(
        "/violations",
        StaticFiles(directory=str(VIOLATIONS_DIR)),
        name="violations",
    )

# Mount thư mục ảnh học sinh tại /stuface/
if STUFACE_DIR.exists():
    app.mount(
        "/stuface",
        StaticFiles(directory=str(STUFACE_DIR)),
        name="stuface",
    )

# Mount toàn bộ static/ tại /static/
if STATIC_DIR.exists():
    app.mount(
        "/static",
        StaticFiles(directory=str(STATIC_DIR)),
        name="static",
    )


# ──────────────────────────────────────────────────────────────
#  MIDDLEWARE — Request ID + Timing
# ──────────────────────────────────────────────────────────────

@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    rid   = str(uuid.uuid4())[:8]
    start = time.perf_counter()
    request.state.request_id = rid
    response = await call_next(request)
    elapsed  = (time.perf_counter() - start) * 1000
    response.headers["X-Request-ID"]   = rid
    response.headers["X-Process-Time"] = f"{elapsed:.1f}ms"
    return response


# ──────────────────────────────────────────────────────────────
#  DEPENDENCY — API Key Guard (optional)
# ──────────────────────────────────────────────────────────────

async def require_api_key(request: Request) -> None:
    """Kiểm tra header X-API-Key nếu API_SECRET_KEY được cấu hình."""
    if not API_SECRET_KEY:
        return   # Không cần auth
    key = request.headers.get("X-API-Key", "")
    if key != API_SECRET_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API Key không hợp lệ hoặc thiếu header X-API-Key.",
        )


# ──────────────────────────────────────────────────────────────
#  ROOT — Serve PWA Dashboard
# ──────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse, tags=["PWA"])
async def serve_dashboard():
    """
    Phục vụ PWA Web Dashboard (static/index.html).
    Nếu chưa có file, trả về trang hướng dẫn tạm.
    """
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path), media_type="text/html")

    # Fallback placeholder
    return HTMLResponse(content="""
    <!DOCTYPE html><html lang="vi"><head>
    <meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>STEM Cloud Server</title>
    <style>body{background:#0d1117;color:#c9d1d9;font-family:sans-serif;display:flex;
    align-items:center;justify-content:center;min-height:100vh;flex-direction:column;gap:16px}
    h1{color:#58a6ff}code{background:#161b22;padding:4px 10px;border-radius:6px;
    font-size:.85rem;color:#e3b341}</style></head><body>
    <h1>📡 STEM Cloud Server v1.0</h1>
    <p>Server đang chạy. Đặt file <code>static/index.html</code> để hiển thị PWA Dashboard.</p>
    <p>API Docs: <a href="/docs" style="color:#58a6ff">/docs</a> &nbsp;|&nbsp;
    Health: <a href="/health" style="color:#58a6ff">/health</a></p>
    </body></html>
    """)


# ──────────────────────────────────────────────────────────────
#  WEBSOCKET — /ws/live
# ──────────────────────────────────────────────────────────────

@app.websocket("/ws/live")
async def websocket_live(ws: WebSocket):
    """
    WebSocket endpoint real-time.

    Giao thức frame (JSON):
      Server → Client:
        { "event": "connected",  "client_id": "...", "server_time": "..." }
        { "event": "log",        "data": { AttendanceEvent fields } }
        { "event": "violation",  "data": { ViolationEvent + photo_url } }
        { "event": "stats",      "data": { StatsResponse fields } }
        { "event": "mot_update", "data": [ { track_id, ... } ] }
        { "event": "ping",       "server_time": "...", "clients": N }

      Client → Server:
        { "type": "subscribe", "channels": ["log","violation","stats"] }
        { "type": "ping" }
        { "type": "request_stats" }
    """
    cid = await ws_manager.connect(ws)
    try:
        # Push stats ngay khi connect
        try:
            snapshot = await build_stats_snapshot()
            await ws_manager._send_one(cid, ws, {"event": "stats", "data": snapshot})
        except Exception:
            pass

        # Lắng nghe messages từ client
        while True:
            try:
                raw = await asyncio.wait_for(ws.receive_text(), timeout=WS_PING_INTERVAL + 5)
                msg = json.loads(raw)
                msg_type = msg.get("type", "")

                if msg_type == "ping":
                    await ws_manager._send_one(cid, ws, {
                        "event": "pong",
                        "server_time": datetime.now().isoformat(),
                    })

                elif msg_type == "request_stats":
                    snapshot = await build_stats_snapshot()
                    await ws_manager._send_one(cid, ws, {
                        "event": "stats",
                        "data":  snapshot,
                    })

            except asyncio.TimeoutError:
                # Không nhận được gì trong timeout — gửi ping
                await ws_manager._send_one(cid, ws, {
                    "event":       "ping",
                    "server_time": datetime.now().isoformat(),
                })

    except WebSocketDisconnect:
        log.info(f"[WS] Client {cid} đã ngắt kết nối bình thường.")
    except Exception as e:
        log.warning(f"[WS] Client {cid} lỗi: {e}")
    finally:
        await ws_manager.disconnect(cid)


# ──────────────────────────────────────────────────────────────
#  REST API v1
# ──────────────────────────────────────────────────────────────

# ── POST /api/v1/attendance ──────────────────────────────────

@app.post(
    "/api/v1/attendance",
    status_code = status.HTTP_202_ACCEPTED,
    tags        = ["Edge API"],
    summary     = "Tiếp nhận sự kiện điểm danh từ Pi 4",
)
async def receive_attendance(
    event: AttendanceEvent,
    background_tasks: BackgroundTasks,
    _auth: None = Depends(require_api_key),
):
    """
    Pi 4 Edge Client gọi endpoint này mỗi khi có học sinh quét QR / nhận diện khuôn mặt.

    - Phản hồi ngay **202 Accepted** (không chờ ghi DB).
    - Đưa I/O (SQLite + Sheets) vào **background worker**.
    - **Broadcast WebSocket** đến tất cả PWA client.
    """
    data = event.model_dump()

    # 1. Ghi I/O qua async worker (non-blocking)
    await io_worker.put_task("LOG_ATTENDANCE", data)

    # 2. Broadcast real-time đến tất cả WS clients
    ws_payload = {
        "event": "log",
        "data":  {
            "ma_hs":      event.ma_hs,
            "ho_ten":     event.ho_ten,
            "trang_thai": event.trang_thai,
            "thoi_gian":  event.thoi_gian,
            "lop":        event.lop,
            "device_id":  event.device_id,
        },
    }
    sent = await ws_manager.broadcast(ws_payload)

    log.info(
        f"[ATT] {event.ma_hs} {event.trang_thai} — broadcast {sent} clients"
    )

    return {
        "status":    "accepted",
        "ma_hs":     event.ma_hs,
        "thoi_gian": event.thoi_gian,
        "ws_sent":   sent,
    }


# ── POST /api/v1/violation ───────────────────────────────────

@app.post(
    "/api/v1/violation",
    status_code = status.HTTP_202_ACCEPTED,
    tags        = ["Edge API"],
    summary     = "Tiếp nhận ảnh bằng chứng & metadata vi phạm từ Pi 4",
)
async def receive_violation(
    ma_hs:     str          = Form(...),
    ho_ten:    str          = Form(...),
    mo_ta:     str          = Form(...),
    thoi_gian: Optional[str] = Form(None),
    device_id: Optional[str] = Form(None),
    photo:     Optional[UploadFile] = File(None),
    _auth:     None         = Depends(require_api_key),
):
    """
    Pi 4 gửi ảnh vi phạm (multipart/form-data):
    - `photo` (file): Ảnh JPEG vi phạm (chân dung hoặc toàn cảnh).
    - `ma_hs`, `ho_ten`, `mo_ta`: Metadata.

    Server lưu ảnh vào `data/violations/` và broadcast WebSocket.
    """
    ts        = thoi_gian or datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    ten_file  = ""
    duong_dan = ""

    # Lưu file ảnh nếu có
    if photo and photo.filename:
        ext      = Path(photo.filename).suffix.lower() or ".jpg"
        ts_safe  = datetime.now().strftime("%Y%m%d_%H%M%S")
        ten_file = f"vio_{ma_hs}_{ts_safe}{ext}"
        dest     = VIOLATIONS_DIR / ten_file
        try:
            async with aiosqlite.connect(str(DB_PATH)):
                pass  # dummy — just ensure event loop running
            with dest.open("wb") as f:
                shutil.copyfileobj(photo.file, f)
            duong_dan = str(dest)
            log.info(f"[VIO] Đã lưu ảnh vi phạm: {ten_file}")
        except Exception as e:
            log.error(f"[VIO] Lỗi lưu ảnh: {e}")

    photo_url = f"/violations/{ten_file}" if ten_file else None

    data = {
        "thoi_gian": ts,
        "ma_hs":     ma_hs,
        "ho_ten":    ho_ten,
        "mo_ta":     mo_ta,
        "ten_file":  ten_file,
        "duong_dan": duong_dan,
    }

    # 1. Ghi I/O qua worker
    await io_worker.put_task("LOG_VIOLATION", data)

    # 2. Broadcast WebSocket
    ws_payload = {
        "event": "violation",
        "data":  {
            "ma_hs":     ma_hs,
            "ho_ten":    ho_ten,
            "mo_ta":     mo_ta,
            "thoi_gian": ts,
            "ten_file":  ten_file,
            "photo_url": photo_url,
            "device_id": device_id,
        },
    }
    sent = await ws_manager.broadcast(ws_payload)

    log.info(f"[VIO] {ma_hs} — {mo_ta} — photo:{ten_file} — broadcast {sent}")

    return {
        "status":    "accepted",
        "ma_hs":     ma_hs,
        "ten_file":  ten_file,
        "photo_url": photo_url,
        "ws_sent":   sent,
    }


# ── POST /api/v1/mot_update ──────────────────────────────────

@app.post(
    "/api/v1/mot_update",
    status_code = status.HTTP_202_ACCEPTED,
    tags        = ["Edge API"],
    summary     = "Cập nhật danh sách MOT tracks từ Pi 4 (không lưu DB)",
)
async def receive_mot_update(
    tracks:  List[Dict[str, Any]],
    _auth:   None = Depends(require_api_key),
):
    """
    Pi 4 gửi danh sách tracks đang theo dõi (Multi-Object Tracking).
    Server chỉ broadcast đến WS clients — KHÔNG ghi DB (ephemeral).
    """
    sent = await ws_manager.broadcast({
        "event":       "mot_update",
        "data":        tracks,
        "server_time": datetime.now().isoformat(),
    })
    return {"status": "broadcast", "tracks": len(tracks), "ws_sent": sent}


# ── GET /api/v1/stats ────────────────────────────────────────

@app.get(
    "/api/v1/stats",
    response_model = StatsResponse,
    tags           = ["Dashboard"],
    summary        = "Thống kê sĩ số hôm nay",
)
async def get_stats(_auth: None = Depends(require_api_key)):
    """
    Trả về snapshot thống kê tổng hợp của ngày hôm nay:
    - Tổng học sinh, Có mặt, Vắng mặt, Tỉ lệ
    - Số vi phạm
    - Số MOT tracks (unique IDs đã quét)
    """
    try:
        snapshot = await build_stats_snapshot()
        return snapshot
    except Exception as e:
        log.error(f"[API] /stats error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ── GET /api/v1/students ─────────────────────────────────────

@app.get(
    "/api/v1/students",
    response_model = List[StudentRecord],
    tags           = ["Dashboard"],
    summary        = "Danh sách toàn bộ học sinh",
)
async def get_students(
    lop:    Optional[str] = None,
    search: Optional[str] = None,
    limit:  int           = 200,
    offset: int           = 0,
    _auth:  None          = Depends(require_api_key),
):
    """
    Trả về danh sách học sinh từ bảng `HocSinh`.
    - `lop`: lọc theo lớp (tuỳ chọn)
    - `search`: tìm kiếm theo tên hoặc mã HS
    - `limit` / `offset`: phân trang
    """
    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            db.row_factory = aiosqlite.Row
            conditions = []
            params: List[Any] = []

            if lop:
                conditions.append("lop = ?")
                params.append(lop)
            if search:
                conditions.append("(ho_ten LIKE ? OR ma_hs LIKE ?)")
                params.extend([f"%{search}%", f"%{search}%"])

            where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
            query = f"SELECT ma_hs, ho_ten, lop, ngay_sinh, sdt_phu_huynh, ten_phu_huynh, photo_url, status FROM HocSinh {where} ORDER BY lop, ho_ten LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            rows = await (await db.execute(query, params)).fetchall()
            return [
                {
                    "ma_hs":         r["ma_hs"],
                    "ho_ten":        r["ho_ten"],
                    "lop":           r["lop"],
                    "ngay_sinh":     r["ngay_sinh"] if "ngay_sinh" in r.keys() else None,
                    "sdt_phu_huynh": r["sdt_phu_huynh"] if "sdt_phu_huynh" in r.keys() else None,
                    "ten_phu_huynh": r["ten_phu_huynh"] if "ten_phu_huynh" in r.keys() else None,
                    "photo_url":     r["photo_url"] if "photo_url" in r.keys() else None,
                    "status":        r["status"] if "status" in r.keys() else "APPROVED",
                }
                for r in rows
            ]
    except Exception as e:
        log.error(f"[API] /students error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ── POST /api/v1/students/register ───────────────────────────

def _clean_ascii(text: str) -> str:
    import unicodedata
    nfkd = unicodedata.normalize('NFKD', text)
    ascii_txt = "".join([c for c in nfkd if not unicodedata.combining(c)])
    return re.sub(r'[^a-zA-Z0-9_]', '', ascii_txt.replace(' ', '_'))


@app.post(
    "/api/v1/students/register",
    status_code = status.HTTP_201_CREATED,
    tags        = ["Students"],
    summary     = "Đăng ký học sinh mới trực tuyến kèm chụp ảnh",
)
async def register_student(
    ho_ten:        str                  = Form(...),
    lop:           str                  = Form(...),
    ma_hs:         Optional[str]        = Form(None),
    ngay_sinh:     Optional[str]        = Form(None),
    sdt_phu_huynh: Optional[str]        = Form(None),
    ten_phu_huynh: Optional[str]        = Form(None),
    photo_base64:  Optional[str]        = Form(None),
    photo:         Optional[UploadFile] = File(None),
    direct_approve: Optional[bool]      = Form(False),
):
    """
    Học sinh / Phụ huynh / GVCN đăng ký học sinh trực tuyến từ Web App.
    - Lưu ảnh vào data/stuface/
    - Lưu thông tin vào SQLite HocSinh
    - Trạng thái: 'APPROVED' nếu GVCN tạo, 'PENDING' nếu học sinh tự đăng ký
    - Broadcast WebSocket sự kiện tới các trang quản trị
    """
    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            db.row_factory = aiosqlite.Row

            # 1. Tự sinh mã học sinh nếu chưa có
            student_id = ma_hs.strip().upper() if (ma_hs and ma_hs.strip()) else None
            if not student_id:
                rows = await (await db.execute("SELECT ma_hs FROM HocSinh WHERE ma_hs LIKE 'HS%'")).fetchall()
                max_num = 0
                for r in rows:
                    m = re.match(r'HS(\d+)', r[0], re.IGNORECASE)
                    if m:
                        num = int(m.group(1))
                        if num > max_num:
                            max_num = num
                student_id = f"HS{max_num + 1:03d}"

            # 2. Xử lý lưu ảnh chân dung
            photo_url = None
            clean_name = _clean_ascii(ho_ten)
            file_name = f"{student_id}_{clean_name}.jpg"
            dest_path = STUFACE_DIR / file_name

            if photo and photo.filename:
                contents = await photo.read()
                with open(dest_path, "wb") as f:
                    f.write(contents)
                photo_url = f"/stuface/{file_name}"
            elif photo_base64 and len(photo_base64) > 50:
                # Base64 data URL từ webcam (data:image/jpeg;base64,...)
                if "," in photo_base64:
                    photo_base64 = photo_base64.split(",", 1)[1]
                img_data = base64.b64decode(photo_base64)
                with open(dest_path, "wb") as f:
                    f.write(img_data)
                photo_url = f"/stuface/{file_name}"

            # 3. Trạng thái phê duyệt
            initial_status = "APPROVED" if direct_approve else "PENDING"

            # 4. Ghi DB
            await db.execute(
                """
                INSERT OR REPLACE INTO HocSinh 
                (ma_hs, ho_ten, lop, ngay_sinh, sdt_phu_huynh, ten_phu_huynh, photo_url, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (student_id, ho_ten.strip(), lop.strip(), ngay_sinh, sdt_phu_huynh, ten_phu_huynh, photo_url, initial_status)
            )
            await db.commit()

        # 5. Broadcast WebSocket
        await ws_manager.broadcast({
            "event": "student_registered",
            "data": {
                "ma_hs": student_id,
                "ho_ten": ho_ten,
                "lop": lop,
                "photo_url": photo_url,
                "status": initial_status,
                "time": datetime.now().isoformat()
            }
        })

        return {
            "status": "success",
            "message": "Đăng ký học sinh thành công",
            "student": {
                "ma_hs": student_id,
                "ho_ten": ho_ten,
                "lop": lop,
                "photo_url": photo_url,
                "status": initial_status
            }
        }
    except Exception as e:
        log.error(f"[API] Register student error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ── GET /api/v1/students/pending ─────────────────────────────

@app.get(
    "/api/v1/students/pending",
    tags    = ["Students"],
    summary = "Danh sách học sinh chờ GVCN phê duyệt",
)
async def get_pending_students(lop: Optional[str] = None):
    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            db.row_factory = aiosqlite.Row
            query = "SELECT ma_hs, ho_ten, lop, ngay_sinh, sdt_phu_huynh, ten_phu_huynh, photo_url, status, tao_luc FROM HocSinh WHERE status = 'PENDING'"
            params = []
            if lop:
                query += " AND lop = ?"
                params.append(lop)
            query += " ORDER BY tao_luc DESC"
            rows = await (await db.execute(query, params)).fetchall()
            return [dict(r) for r in rows]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── POST /api/v1/students/{ma_hs}/approve ────────────────────

@app.post(
    "/api/v1/students/{ma_hs}/approve",
    tags    = ["Students"],
    summary = "GVCN phê duyệt học sinh 1-chạm",
)
async def approve_student(ma_hs: str):
    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            await db.execute("UPDATE HocSinh SET status = 'APPROVED' WHERE ma_hs = ?", (ma_hs,))
            await db.commit()

        await ws_manager.broadcast({
            "event": "student_approved",
            "data": {"ma_hs": ma_hs}
        })
        return {"status": "success", "message": f"Đã duyệt học sinh {ma_hs}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── POST /api/v1/students/{ma_hs}/reject ─────────────────────

@app.post(
    "/api/v1/students/{ma_hs}/reject",
    tags    = ["Students"],
    summary = "Từ chối hồ sơ đăng ký của học sinh",
)
async def reject_student(ma_hs: str):
    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            await db.execute("UPDATE HocSinh SET status = 'REJECTED' WHERE ma_hs = ?", (ma_hs,))
            await db.commit()
        return {"status": "success", "message": f"Đã từ chối học sinh {ma_hs}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── DELETE /api/v1/students/{ma_hs} ──────────────────────────

@app.delete(
    "/api/v1/students/{ma_hs}",
    tags    = ["Students"],
    summary = "Xóa học sinh khỏi hệ thống",
)
async def delete_student(ma_hs: str):
    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            await db.execute("DELETE FROM HocSinh WHERE ma_hs = ?", (ma_hs,))
            await db.commit()
        return {"status": "success", "message": f"Đã xóa học sinh {ma_hs}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── POST /api/v1/students/import-batch ───────────────────────

@app.post(
    "/api/v1/students/import-batch",
    tags    = ["Students"],
    summary = "Import danh sách học sinh từ file Excel/CSV",
)
async def import_students_batch(students: List[Dict[str, Any]]):
    try:
        count = 0
        async with aiosqlite.connect(str(DB_PATH)) as db:
            for s in students:
                ma_hs = s.get("ma_hs", "").strip()
                ho_ten = s.get("ho_ten", "").strip()
                lop = s.get("lop", "").strip()
                if not ma_hs or not ho_ten:
                    continue
                ngay_sinh = s.get("ngay_sinh", "")
                sdt = s.get("sdt_phu_huynh", "")
                ten_ph = s.get("ten_phu_huynh", "")
                await db.execute(
                    """
                    INSERT OR REPLACE INTO HocSinh 
                    (ma_hs, ho_ten, lop, ngay_sinh, sdt_phu_huynh, ten_phu_huynh, status)
                    VALUES (?, ?, ?, ?, ?, ?, 'APPROVED')
                    """,
                    (ma_hs, ho_ten, lop, ngay_sinh, sdt, ten_ph)
                )
                count += 1
            await db.commit()
        return {"status": "success", "imported_count": count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── GET & POST /api/v1/classes ───────────────────────────────

@app.get(
    "/api/v1/classes",
    tags    = ["Classes"],
    summary = "Danh sách lớp học và sĩ số",
)
async def get_classes():
    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            db.row_factory = aiosqlite.Row
            # Lấy danh sách lớp kèm đếm sĩ số
            query = """
            SELECT c.id, c.name, c.grade, c.teacher_name, c.invite_code, 
                   COUNT(h.ma_hs) AS total_students
            FROM classes c
            LEFT JOIN HocSinh h ON c.name = h.lop AND h.status = 'APPROVED'
            GROUP BY c.id, c.name
            ORDER BY c.grade, c.name
            """
            rows = await (await db.execute(query)).fetchall()
            return [dict(r) for r in rows]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post(
    "/api/v1/classes",
    status_code = status.HTTP_201_CREATED,
    tags        = ["Classes"],
    summary     = "Tạo lớp học mới trên Web",
)
async def create_class(c: ClassCreate):
    try:
        inv_code = f"INV-{c.name.upper()}"
        async with aiosqlite.connect(str(DB_PATH)) as db:
            await db.execute(
                "INSERT INTO classes (name, grade, teacher_name, invite_code) VALUES (?, ?, ?, ?)",
                (c.name.strip(), c.grade.strip(), c.teacher_name.strip(), inv_code)
            )
            await db.commit()
        return {"status": "success", "message": f"Đã tạo lớp {c.name}", "invite_code": inv_code}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── GET /api/v1/students/search (Dành cho Phụ Huynh) ─────────

@app.get(
    "/api/v1/students/search",
    tags    = ["Parent Portal"],
    summary = "Tìm kiếm học sinh theo tên/lớp cho phụ huynh (Low-Tech)",
)
async def search_students_for_parents(
    q:   Optional[str] = None,
    lop: Optional[str] = None,
    limit: int = 50,
):
    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            db.row_factory = aiosqlite.Row
            conditions = ["status = 'APPROVED'"]
            params: List[Any] = []

            if lop and lop.strip():
                conditions.append("lop = ?")
                params.append(lop.strip())
            if q and q.strip():
                conditions.append("(ho_ten LIKE ? OR ma_hs LIKE ?)")
                params.extend([f"%{q.strip()}%", f"%{q.strip()}%"])

            where = "WHERE " + " AND ".join(conditions)
            query = f"SELECT ma_hs, ho_ten, lop, ngay_sinh, photo_url FROM HocSinh {where} ORDER BY lop, ho_ten LIMIT ?"
            params.append(limit)

            rows = await (await db.execute(query, params)).fetchall()
            return [dict(r) for r in rows]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── POST /api/v1/parent/link ─────────────────────────────────

@app.post(
    "/api/v1/parent/link",
    tags    = ["Parent Portal"],
    summary = "Phụ huynh liên kết với học sinh bằng Tên + SĐT",
)
async def link_parent_to_student(req: ParentLinkRequest):
    try:
        today = datetime.now().strftime("%d/%m/%Y")
        async with aiosqlite.connect(str(DB_PATH)) as db:
            db.row_factory = aiosqlite.Row

            # 1. Cập nhật thông tin phụ huynh vào học sinh
            await db.execute(
                "UPDATE HocSinh SET ten_phu_huynh = ?, sdt_phu_huynh = ? WHERE ma_hs = ?",
                (req.parent_name.strip(), req.parent_phone.strip(), req.ma_hs.strip())
            )
            await db.commit()

            # 2. Lấy thông tin học sinh
            stu = await (await db.execute("SELECT * FROM HocSinh WHERE ma_hs = ?", (req.ma_hs.strip(),))).fetchone()
            if not stu:
                raise HTTPException(status_code=404, detail="Không tìm thấy học sinh")

            # 3. Lấy trạng thái điểm danh hôm nay
            logs = await (await db.execute(
                "SELECT * FROM offline_log WHERE ma_hs = ? AND thoi_gian LIKE ? ORDER BY id DESC",
                (req.ma_hs.strip(), f"{today}%")
            )).fetchall()

            # 4. Lấy vi phạm nếu có
            vios = await (await db.execute(
                "SELECT * FROM offline_violation WHERE ma_hs = ? AND thoi_gian LIKE ? ORDER BY id DESC",
                (req.ma_hs.strip(), f"{today}%")
            )).fetchall()

        latest_log = dict(logs[0]) if logs else None
        return {
            "status": "success",
            "student": dict(stu),
            "today_attendance": {
                "present": bool(logs and len(logs) % 2 == 1),
                "latest_time": latest_log.get("thoi_gian") if latest_log else None,
                "latest_status": latest_log.get("trang_thai") if latest_log else "Chưa điểm danh",
                "violations_today": len(vios),
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── GET /api/v1/attendance/history/{ma_hs} ───────────────────

@app.get(
    "/api/v1/attendance/history/{ma_hs}",
    tags    = ["Parent Portal"],
    summary = "Xem lịch sử điểm danh & ảnh đối chứng của học sinh",
)
async def get_student_history(ma_hs: str, limit: int = 30):
    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            db.row_factory = aiosqlite.Row

            logs = await (await db.execute(
                "SELECT * FROM offline_log WHERE ma_hs = ? ORDER BY id DESC LIMIT ?",
                (ma_hs, limit)
            )).fetchall()

            vios = await (await db.execute(
                "SELECT * FROM offline_violation WHERE ma_hs = ? ORDER BY id DESC LIMIT ?",
                (ma_hs, limit)
            )).fetchall()

            vios_list = []
            for v in vios:
                d = dict(v)
                d["photo_url"] = f"/violations/{d['ten_file']}" if d.get("ten_file") else None
                vios_list.append(d)

            return {
                "ma_hs": ma_hs,
                "attendance_logs": [dict(l) for l in logs],
                "violations": vios_list,
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── DISPUTES & LEAVE REQUESTS API ────────────────────────────

@app.post(
    "/api/v1/disputes",
    status_code = status.HTTP_201_CREATED,
    tags        = ["Disputes"],
    summary     = "Học sinh/Phụ huynh gửi khiếu nại nề nếp",
)
async def create_dispute(d: DisputeCreate):
    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            await db.execute(
                """
                INSERT INTO disputes (attendance_log_id, ma_hs, ho_ten, lop, reason, proof_image_url, status)
                VALUES (?, ?, ?, ?, ?, ?, 'PENDING')
                """,
                (d.attendance_log_id, d.ma_hs, d.ho_ten, d.lop, d.reason, d.proof_image_url)
            )
            await db.commit()

        await ws_manager.broadcast({
            "event": "new_dispute",
            "data": {"ma_hs": d.ma_hs, "ho_ten": d.ho_ten, "reason": d.reason}
        })
        return {"status": "success", "message": "Đã gửi khiếu nại thành công"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get(
    "/api/v1/disputes",
    tags    = ["Disputes"],
    summary = "Danh sách khiếu nại chờ xử lý",
)
async def get_disputes(status_filter: Optional[str] = None):
    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            db.row_factory = aiosqlite.Row
            query = "SELECT * FROM disputes"
            params = []
            if status_filter:
                query += " WHERE status = ?"
                params.append(status_filter)
            query += " ORDER BY id DESC"
            rows = await (await db.execute(query, params)).fetchall()
            return [dict(r) for r in rows]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post(
    "/api/v1/disputes/{dispute_id}/resolve",
    tags    = ["Disputes"],
    summary = "Duyệt hoặc từ chối khiếu nại",
)
async def resolve_dispute(dispute_id: int, action: str = Form(...), note: Optional[str] = Form("")):
    try:
        st = "APPROVED" if action.lower() == "approve" else "REJECTED"
        now_str = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        async with aiosqlite.connect(str(DB_PATH)) as db:
            await db.execute(
                "UPDATE disputes SET status = ?, resolution_note = ?, resolved_at = ? WHERE id = ?",
                (st, note, now_str, dispute_id)
            )
            await db.commit()
        return {"status": "success", "message": f"Khiếu nại đã được cập nhật thành {st}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post(
    "/api/v1/leave-requests",
    status_code = status.HTTP_201_CREATED,
    tags        = ["Leave Requests"],
    summary     = "Phụ huynh gửi đơn xin nghỉ phép cho con",
)
async def create_leave_request(req: LeaveRequestCreate):
    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            await db.execute(
                """
                INSERT INTO leave_requests (ma_hs, ho_ten, lop, parent_name, parent_phone, start_date, end_date, reason, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'PENDING')
                """,
                (req.ma_hs, req.ho_ten, req.lop, req.parent_name, req.parent_phone, req.start_date, req.end_date, req.reason)
            )
            await db.commit()

        await ws_manager.broadcast({
            "event": "new_leave_request",
            "data": {"ma_hs": req.ma_hs, "ho_ten": req.ho_ten, "parent_name": req.parent_name}
        })
        return {"status": "success", "message": "Đã gửi đơn xin nghỉ phép thành công"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get(
    "/api/v1/leave-requests",
    tags    = ["Leave Requests"],
    summary = "Danh sách đơn xin nghỉ phép",
)
async def get_leave_requests(lop: Optional[str] = None):
    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            db.row_factory = aiosqlite.Row
            query = "SELECT * FROM leave_requests"
            params = []
            if lop:
                query += " WHERE lop = ?"
                params.append(lop)
            query += " ORDER BY id DESC"
            rows = await (await db.execute(query, params)).fetchall()
            return [dict(r) for r in rows]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post(
    "/api/v1/leave-requests/{req_id}/approve",
    tags    = ["Leave Requests"],
    summary = "GVCN duyệt đơn xin nghỉ phép",
)
async def approve_leave_request(req_id: int, approved_by: Optional[str] = Form("GVCN")):
    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            await db.execute(
                "UPDATE leave_requests SET status = 'APPROVED', approved_by = ? WHERE id = ?",
                (approved_by, req_id)
            )
            await db.commit()
        return {"status": "success", "message": "Đã duyệt đơn xin phép thành công"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── GET /api/v1/edge/sync-students ───────────────────────────

@app.get(
    "/api/v1/edge/sync-students",
    tags    = ["Edge API"],
    summary = "Đồng bộ danh sách học sinh hợp lệ cho Camera AI",
)
async def sync_students_for_edge():
    """
    Trả về toàn bộ danh sách học sinh đã duyệt kèm đường dẫn ảnh cục bộ
    để Camera trạm AI tự động nạp nhận diện mà không cần khởi động lại.
    """
    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            db.row_factory = aiosqlite.Row
            rows = await (await db.execute(
                "SELECT ma_hs, ho_ten, lop, photo_url FROM HocSinh WHERE status = 'APPROVED'"
            )).fetchall()

            students_data = []
            for r in rows:
                p_url = r["photo_url"]
                local_path = None
                if p_url and p_url.startswith("/stuface/"):
                    local_path = str(STUFACE_DIR / p_url.replace("/stuface/", ""))
                students_data.append({
                    "ma_hs": r["ma_hs"],
                    "ho_ten": r["ho_ten"],
                    "lop": r["lop"],
                    "photo_url": p_url,
                    "local_path": local_path,
                })
            return {"count": len(students_data), "students": students_data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── GET /api/v1/logs ─────────────────────────────────────────

@app.get(
    "/api/v1/logs",
    tags    = ["Dashboard"],
    summary = "Nhật ký điểm danh gần nhất",
)
async def get_logs(
    limit: int           = 30,
    date:  Optional[str] = None,
    ma_hs: Optional[str] = None,
    _auth: None          = Depends(require_api_key),
):
    """
    Trả về danh sách lượt điểm danh từ `offline_log`.
    - `date`: lọc theo ngày định dạng `dd/mm/yyyy`
    - `ma_hs`: lọc theo mã học sinh
    - `limit`: tối đa bao nhiêu bản ghi (default: 30)
    """
    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            db.row_factory = aiosqlite.Row
            conditions = []
            params: List[Any] = []

            if date:
                conditions.append("thoi_gian LIKE ?")
                params.append(f"{date}%")
            if ma_hs:
                conditions.append("ma_hs = ?")
                params.append(ma_hs)

            where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
            rows  = await (await db.execute(
                f"SELECT id, thoi_gian, ma_hs, ho_ten, trang_thai, synced"
                f" FROM offline_log {where} ORDER BY id DESC LIMIT ?",
                params + [limit],
            )).fetchall()

            return [dict(r) for r in rows]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── GET /api/v1/violations ───────────────────────────────────

@app.get(
    "/api/v1/violations",
    tags    = ["Dashboard"],
    summary = "Danh sách vi phạm gần nhất kèm URL ảnh",
)
async def get_violations(
    limit: int           = 20,
    date:  Optional[str] = None,
    _auth: None          = Depends(require_api_key),
):
    """
    Trả về danh sách vi phạm từ `offline_violation`, kèm trường `photo_url`.
    """
    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            db.row_factory = aiosqlite.Row
            conditions = []
            params: List[Any] = []

            if date:
                conditions.append("thoi_gian LIKE ?")
                params.append(f"{date}%")

            where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
            rows  = await (await db.execute(
                f"SELECT id, thoi_gian, ma_hs, ho_ten, mo_ta, ten_file, duong_dan, synced"
                f" FROM offline_violation {where} ORDER BY id DESC LIMIT ?",
                params + [limit],
            )).fetchall()

            results = []
            for r in rows:
                d = dict(r)
                d["photo_url"] = f"/violations/{d['ten_file']}" if d.get("ten_file") else None
                results.append(d)
            return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── GET /api/v1/summary/today ────────────────────────────────

@app.post(
    "/api/v1/summary",
    status_code = status.HTTP_202_ACCEPTED,
    tags        = ["Edge API"],
    summary     = "Ghi tổng kết ngày từ Pi 4 lên Sheets",
)
async def write_summary(
    data:  Dict[str, Any],
    _auth: None = Depends(require_api_key),
):
    """
    Pi 4 gửi tổng kết cuối ngày.
    Fields: ngay, tong_hs, co_mat, vang_mat, vi_pham, gio_bat_dau, gio_ket_thuc.
    """
    # Ghi vào SQLite TongKet
    async with aiosqlite.connect(str(DB_PATH)) as db:
        await db.execute(
            "INSERT OR REPLACE INTO TongKet"
            " (ngay, tong_hs, co_mat, vang_mat, vi_pham, gio_bat_dau, gio_ket_thuc)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                data.get("ngay", datetime.now().strftime("%d/%m/%Y")),
                data.get("tong_hs", 0),
                data.get("co_mat",  0),
                data.get("vang_mat", 0),
                data.get("vi_pham", 0),
                data.get("gio_bat_dau", ""),
                data.get("gio_ket_thuc", ""),
            ),
        )
        await db.commit()

    # Ghi Sheets qua worker
    await io_worker.put_task("WRITE_SUMMARY", data)

    return {"status": "accepted"}


# ── GET /health ──────────────────────────────────────────────

@app.get(
    "/health",
    tags    = ["System"],
    summary = "Health check & server info",
)
async def health_check():
    """Trả về trạng thái server, số clients WS, queue size worker."""
    db_ok = False
    try:
        async with aiosqlite.connect(str(DB_PATH)) as db:
            await db.execute("SELECT 1")
        db_ok = True
    except Exception:
        pass

    return {
        "status":          "ok" if db_ok else "degraded",
        "version":         "1.0.0",
        "server_time":     datetime.now().isoformat(),
        "db_ok":           db_ok,
        "ws_clients":      ws_manager.client_count,
        "ws_total_msgs":   ws_manager.total_messages,
        "worker_processed": io_worker.processed,
        "worker_failed":   io_worker.failed,
        "worker_queue":    io_worker.queue_size,
        "sheets_enabled":  SHEETS_ENABLE,
        "static_exists":   STATIC_DIR.exists(),
        "violations_dir":  str(VIOLATIONS_DIR),
    }


# ──────────────────────────────────────────────────────────────
#  EXCEPTION HANDLERS
# ──────────────────────────────────────────────────────────────

@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    # SPA fallback: trả về index.html cho bất kỳ path không khớp route
    index_path = STATIC_DIR / "index.html"
    if index_path.exists() and request.headers.get("accept", "").startswith("text/html"):
        return FileResponse(str(index_path), media_type="text/html")
    return JSONResponse({"detail": "Not found", "path": str(request.url.path)}, status_code=404)


@app.exception_handler(500)
async def server_error_handler(request: Request, exc: Exception):
    log.error(f"[500] {request.method} {request.url}: {exc}\n{traceback.format_exc()}")
    return JSONResponse(
        {"detail": "Internal server error", "error": str(exc)},
        status_code=500,
    )


# ──────────────────────────────────────────────────────────────
#  ENTRYPOINT
# ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    uvicorn.run(
        "cloud_server:app",
        host        = SERVER_HOST,
        port        = SERVER_PORT,
        reload      = False,          # Tắt reload khi production
        log_level   = "info",
        access_log  = True,
        # Tối ưu cho production:
        workers     = 1,              # WebSocket broadcast cần 1 process duy nhất
        loop        = "asyncio",
        timeout_keep_alive = 30,
    )
