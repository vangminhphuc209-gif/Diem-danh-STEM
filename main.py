"""
=================================================
  HE THONG DIEM DANH QR CODE + NHAN DIEN MAT
       + KIEM TRA TRANG PHUC TU DONG
  v5.0 Pro — MULTI-OBJECT TRACKING + ANTI-SPOOFING
             + SMART BEST-SHOT + ASYNC I/O WORKER
=================================================
TU V1-MODIFIED (tinh nang ban them vao):
  [+] FaceEngine 2 lop: Haar nhanh moi frame + face_recognition dinh ky
  [+] Nhan dien NGUOI LA (stranger) - chup + ghi vi pham tu dong
  [+] Sidebar thong tin dep ben canh box khuon mat
  [+] Logic vi pham 3 muc: ok / warn (chua quet) / stranger

TU V2 (bug fix + tinh nang v2):
  [+] BUG FIX: vong lap vo han khi camera mat ket noi -> MAX_CAM_FAILS
  [+] BUG FIX: RAM leak recently_scan, last_results -> don dep dinh ky
  [+] BUG FIX: Unicode crash tren Windows console -> ASCII fallback
  [+] BUG FIX: mat du lieu khi Sheets loi -> SQLite offline buffer
  [+] Phim tat: S=thong ke, R=reload, P=pause mat, A=them mat live
  [+] Tong ket cuoi ngay tu dong len sheet TongKet
  [+] Kiem tra mang realtime hien tren camera
  [+] draw_banner dep voi fade-out
  [+] draw_clock, draw_stats tren camera
  [+] Auto sync offline -> Sheets background

TU V4 & V5 PRO (Multi-Object Tracking, Anti-Spoofing, Visual Flagging,
               Smart Best-Shot Auto Capture, Async I/O Background Queue):
  [+] MultiObjectTracker (IoU + Centroid): theo doi 3-8 nguoi cung luc.
  [+] Spatial Fusion: QR / khuon mat / trang phuc gan vao DUNG track_id.
  [+] UniformChecker: phan tich trang phuc theo quy dinh thu trong tuan.
  [+] AntiSpoofingDetector: phat hien gian lan anh chụp/man hinh.
  [+] Visual Flagging: HUD dong 🟩 Xanh la, 🟨 Vang, 🟥 Do nhap nhay.
  [+] SmartCaptureEngine: chup 2 anh (chan dung + toan canh co watermark).
  [+] BackgroundLogger: luong ghi I/O ngam 0ms delay luong camera.

TU V6 (Multi-Object Tracking + Spatial Fusion — tracker.py):
  [+] MultiObjectTracker (IoU + Centroid, nhe, khong can GPU): moi nguoi
      xuat hien trong camera duoc cap 1 track_id ON DINH, duy tri xuyen
      suot cac frame (ke ca khi tam bi che khuat), thay vi chi dua vao
      "nguoi nhan dien gan nhat" nhu truoc day.
  [+] Spatial Fusion: QR / khuon mat / ket qua trang phuc duoc gan vao
      DUNG track_id theo toa do bounding box, khong con bi nham lan khi
      3-8 hoc sinh dung gan nhau trong khung hinh cung luc.
  [+] Moi track_id mang trang thai DOC LAP: {id, student_id, name,
      qr_scanned, face_matched, uniform_status, is_stranger, status_time}.
  [+] Kiem tra trang phuc gio chay TREN TUNG TRACK dang active (truoc day
      chi cham 1 nguoi dau tien phat hien duoc) -> nhieu hoc sinh diem
      danh + duoc cham trang phuc DOC LAP, dong thoi, khong can xep hang.
  [+] Phim tat moi: T = Bat/tat ve khung debug track_id tren camera.

Cach chay:
    python main.py
"""

import cv2
from pyzbar import pyzbar
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime, date
import time
import sys
import os
import sqlite3
import threading
import socket
from http.server import BaseHTTPRequestHandler, HTTPServer
from io import BytesIO
import queue

from config import (
    SPREADSHEET_NAME, SHEET_LOG, SHEET_STUDENTS, SHEET_VIOLATIONS, SHEET_SUMMARY,
    COOLDOWN_SECONDS, CAMERA_INDEX, CREDENTIALS_FILE, SPREADSHEET_ID,
    FACE_GRACE_SECONDS, VIOLATION_COOLDOWN, FACE_SKIP_FRAMES,
    AUTO_SYNC_INTERVAL, BANNER_DURATION, DB_PATH,
    STREAM_ENABLE, STREAM_PORT, STREAM_QUALITY, STREAM_FPS,
    UNIFORM_CHECK_ENABLE, UNIFORM_CHECK_INTERVAL, UNIFORM_VIOLATION_COOLDOWN,
    ASYNC_CAMERA_ENABLE, ASYNC_WORKER_ENABLE,
    MOT_ENABLE, MOT_DETECT_INTERVAL, MOT_MAX_TRACKS, MOT_MAX_DISAPPEARED,
    MOT_IOU_THRESHOLD, MOT_MAX_CENTROID_DIST, MOT_DRAW_TRACKS,
    MOT_ATTENDANCE_COOLDOWN,
)
from utils import (
    load_students, find_student,
    beep_success, beep_error,
    draw_overlay, draw_banner, draw_clock, draw_stats,
    print_log, NetworkChecker, FPSCounter
)
from face_engine import FaceEngine, ThreadedCamera, AsyncFaceWorker

FACE_LIB_OK = True  # v5.0 su dung OpenCV DNN YuNet + SFace tich hop san trong OpenCV

try:
    from uniform_checker import UniformChecker, COLOR_FAIL, COLOR_UNCLEAR
    UNIFORM_LIB_OK = True
except ImportError as e:
    print(f"[WARN] Khong the nap module trang phuc: {e}")
    print("       He thong van chay binh thuong, chi bo qua kiem tra trang phuc.")
    UNIFORM_LIB_OK = False
    COLOR_FAIL    = (0, 50, 220)
    COLOR_UNCLEAR = (0, 165, 255)

<<<<<<< HEAD
=======
# [v6] MultiObjectTracker + PersonDetector la tinh nang tuy chon: neu loi
# (VD thieu numpy/opencv-contrib) thi he thong van chay binh thuong nhu
# truoc, chi mat phan theo doi da nguoi + spatial fusion.
>>>>>>> ac4abce16ed9522215379031f144774db664083f
try:
    from tracker import MultiObjectTracker
    from person_detector import PersonDetector
    MOT_LIB_OK = True
except ImportError as e:
    print(f"[WARN] Khong the nap module MOT (tracker.py): {e}")
    print("       He thong van chay binh thuong, chi bo qua theo doi da nguoi.")
    MOT_LIB_OK = False

<<<<<<< HEAD
try:
    from anti_spoofing import AntiSpoofingDetector
    SPOOF_LIB_OK = True
except ImportError as e:
    print(f"[WARN] Khong the nap module anti_spoofing: {e}")
    SPOOF_LIB_OK = False

try:
    from smart_capture import SmartCaptureEngine
    SMART_CAP_LIB_OK = True
except ImportError as e:
    print(f"[WARN] Khong the nap module smart_capture: {e}")
    SMART_CAP_LIB_OK = False

try:
    from async_logger import BackgroundLogger
    ASYNC_LOG_LIB_OK = True
except ImportError as e:
    print(f"[WARN] Khong the nap module async_logger: {e}")
    ASYNC_LOG_LIB_OK = False

=======
>>>>>>> ac4abce16ed9522215379031f144774db664083f

# =============================================================================
# MJPEG Stream Server — Phat giao dien da xu ly ve thiet bi camera
# =============================================================================
_stream_lock        = threading.Lock()
_stream_frame_bytes: bytes = b""
_stream_interval    = 1.0 / max(STREAM_FPS, 1)


def _push_stream_frame(frame_bgr):
    """Goi sau khi ve xong overlay — encode JPEG va luu vao buffer chia se."""
    global _stream_frame_bytes
    if not STREAM_ENABLE:
        return
    ok, buf = cv2.imencode(".jpg", frame_bgr,
                           [cv2.IMWRITE_JPEG_QUALITY, STREAM_QUALITY])
    if not ok:
        return
    with _stream_lock:
        _stream_frame_bytes = buf.tobytes()


class _MJPEGHandler(BaseHTTPRequestHandler):
    """HTTP handler phuc vu trang HTML wrapper va luong MJPEG."""

    def log_message(self, fmt, *args):   # tat Apache-style log trong console
        pass

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._serve_html()
        elif self.path == "/stream":
            self._serve_mjpeg()
        else:
            self.send_response(404)
            self.end_headers()

    def _serve_html(self):
        html = (
            "<!DOCTYPE html><html><head>"
            "<meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>Diem Danh STEM - Live Preview v5.0</title>"
            "<style>"
            "body{margin:0;background:#0d1117;display:flex;flex-direction:column;"
            "align-items:center;justify-content:center;min-height:100vh;"
            "color:#c9d1d9;font-family:sans-serif;}"
            "img{width:100%;max-width:1280px;border:2px solid #238636;"
            "border-radius:8px;box-shadow:0 0 24px #0f0a;}"
            "p{margin:10px;font-size:12px;opacity:.6;}"
            "</style></head><body>"
            "<img src='/stream' />"
            "<p>He Thong Diem Danh STEM v5.0 Pro &mdash; Preview truc tiep (lam moi tu dong)</p>"
            "</body></html>"
        )
        body = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _serve_mjpeg(self):
        """Phat lien tuc frame JPEG theo chuan multipart/x-mixed-replace."""
        global _stream_frame_bytes
        self.send_response(200)
        self.send_header("Content-Type",
                         "multipart/x-mixed-replace; boundary=frame")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        last_push = 0.0
        try:
            while True:
                now = time.time()
                if now - last_push < _stream_interval:
                    time.sleep(0.005)
                    continue
                with _stream_lock:
                    data = _stream_frame_bytes
                if not data:
                    time.sleep(0.05)
                    continue
                header = (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n"
                    b"Content-Length: " + str(len(data)).encode() + b"\r\n\r\n"
                )
                self.wfile.write(header + data + b"\r\n")
                self.wfile.flush()
                last_push = now
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass


def _start_stream_server():
    """Khoi dong MJPEG HTTP server trong daemon thread."""
    if not STREAM_ENABLE:
        return
    server = HTTPServer(("", STREAM_PORT), _MJPEGHandler)
    server.daemon_threads = True
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
    except Exception:
        local_ip = "<IP_may_tinh>"
    print(f"[STREAM] Preview server bat dau:")
    print(f"  May tinh nay : http://localhost:{STREAM_PORT}")
    print(f"  Thiet bi cam : http://{local_ip}:{STREAM_PORT}  (mo trinh duyet)")
    print()


# =============================================================================
# Ket noi Google Sheets
# =============================================================================
def connect_sheets():
    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive"
    ]
    try:
        creds  = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE, scope)
        client = gspread.authorize(creds)
        ss     = client.open_by_key(SPREADSHEET_ID) if SPREADSHEET_ID \
                 else client.open(SPREADSHEET_NAME)

        sheet_log = ss.worksheet(SHEET_LOG)
        sheet_stu = ss.worksheet(SHEET_STUDENTS)
        sheet_vio = ss.worksheet(SHEET_VIOLATIONS)

        try:
            sheet_sum = ss.worksheet(SHEET_SUMMARY)
        except gspread.WorksheetNotFound:
            sheet_sum = ss.add_worksheet(title=SHEET_SUMMARY, rows=500, cols=8)
            sheet_sum.append_row(
                ["Ngay", "Tong HS", "Co Mat", "Vang Mat",
                 "Vi Pham", "Nguoi La", "Gio Bat Dau", "Gio Ket Thuc"],
                value_input_option="RAW"
            )
            print(f"[OK] Da tao sheet '{SHEET_SUMMARY}'.")

        print(f"[OK] Da ket noi Google Sheets: '{ss.title}'")
        return sheet_log, sheet_stu, sheet_vio, sheet_sum

    except gspread.WorksheetNotFound as e:
        print(f"[!!] Khong tim thay sheet: {e}")
        print("     Chay 'python setup_sheets.py' truoc.")
        sys.exit(1)
    except FileNotFoundError:
        print(f"[!!] Khong tim thay file '{CREDENTIALS_FILE}'.")
        sys.exit(1)
    except Exception as e:
        print(f"[!!] Loi ket noi Sheets: {e}")
        sys.exit(1)


# =============================================================================
# SQLite offline buffer
# =============================================================================
def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS offline_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            thoi_gian TEXT, ma_hs TEXT, ho_ten TEXT, trang_thai TEXT,
            synced INTEGER DEFAULT 0
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS offline_violation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            thoi_gian TEXT, ma_hs TEXT, ho_ten TEXT, mo_ta TEXT,
            ten_file TEXT, duong_dan TEXT, synced INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    return conn


def save_to_db(conn, rows, synced=0):
    conn.executemany(
        "INSERT INTO offline_log (thoi_gian,ma_hs,ho_ten,trang_thai,synced) VALUES(?,?,?,?,?)",
        [(r[0], r[1], r[2], r[3], synced) for r in rows]
    )
    conn.commit()


def save_violation_to_db(conn, row, synced=0):
    conn.execute(
        "INSERT INTO offline_violation (thoi_gian,ma_hs,ho_ten,mo_ta,ten_file,duong_dan,synced)"
        " VALUES(?,?,?,?,?,?,?)", row + [synced]
    )
    conn.commit()


def sync_offline_to_sheets(conn, sheet_log, sheet_vio):
    rows = conn.execute(
        "SELECT id,thoi_gian,ma_hs,ho_ten,trang_thai FROM offline_log"
        " WHERE synced=0 ORDER BY id LIMIT 50"
    ).fetchall()
    if rows:
        try:
            sheet_log.append_rows([[r[1],r[2],r[3],r[4]] for r in rows],
                                   value_input_option="RAW")
            ids = [r[0] for r in rows]
            conn.execute(
                f"UPDATE offline_log SET synced=1 WHERE id IN ({','.join('?'*len(ids))})", ids
            )
            conn.commit()
            print(f"[SYNC] Dong bo {len(rows)} ban ghi log.")
        except Exception as e:
            print(f"[SYNC] Loi log: {e}")

    vrows = conn.execute(
        "SELECT id,thoi_gian,ma_hs,ho_ten,mo_ta,ten_file,duong_dan"
        " FROM offline_violation WHERE synced=0 LIMIT 20"
    ).fetchall()
    if vrows:
        try:
            sheet_vio.append_rows([[r[1],r[2],r[3],r[4],r[5],r[6]] for r in vrows],
                                   value_input_option="RAW")
            vids = [r[0] for r in vrows]
            conn.execute(
                f"UPDATE offline_violation SET synced=1 WHERE id IN ({','.join('?'*len(vids))})", vids
            )
            conn.commit()
            print(f"[SYNC] Dong bo {len(vrows)} vi pham.")
        except Exception as e:
            print(f"[SYNC] Loi vi pham: {e}")


# =============================================================================
# Cache log hom nay
# =============================================================================
def load_today_log(sheet_log) -> dict:
    today = date.today().strftime("%d/%m/%Y")
    try:
        records = sheet_log.get_all_values()
    except Exception as e:
        print(f"[!!] Khong tai duoc log hom nay: {e}")
        return {}
    count_map = {}
    for row in records[1:]:
        if len(row) >= 2 and row[0].startswith(today):
            sid = row[1]
            count_map[sid] = count_map.get(sid, 0) + 1
    return count_map


def get_status_cache(count_map: dict, student_id: str) -> str:
    if not student_id:
        return "Vao"
    return "Ra" if count_map.get(str(student_id).strip(), 0) % 2 == 1 else "Vao"


# =============================================================================
# Ghi Sheets (fallback SQLite & Background Queue)
# =============================================================================
bg_logger = None

def flush_qr_batch(sheet_log, conn, batch: list) -> bool:
    if not batch:
        return True
    if bg_logger is not None:
        bg_logger.log_attendance_async(batch)
        return True
    try:
        sheet_log.append_rows(batch, value_input_option="RAW")
        save_to_db(conn, batch, synced=1)
        return True
    except Exception as e:
        print(f"[!!] Loi ghi QR Sheets (luu offline): {e}")
        save_to_db(conn, batch, synced=0)
        return False


def log_violation(sheet_vio, conn, student_id, student_name, photo_path, reason="Khong deo the"):
    ts       = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    filename = os.path.basename(photo_path)
    row = [ts, student_id, student_name, reason, filename, photo_path]
    if bg_logger is not None:
        bg_logger.log_violation_async(student_id, student_name, photo_path, reason)
        return
    try:
        sheet_vio.append_row(row, value_input_option="RAW")
        print(f"  [VI PHAM] {ts} | {student_id} | {student_name} | {reason}")
        save_violation_to_db(conn, row, synced=1)
    except Exception as e:
        print(f"  [!!] Loi ghi vi pham (luu offline): {e}")
        save_violation_to_db(conn, row, synced=0)


def write_daily_summary(sheet_sum, count_map, total_students,
                         violation_count, stranger_count, start_time):
    present = sum(1 for c in count_map.values() if c % 2 == 1)
    if bg_logger is not None:
        bg_logger.write_summary_async(total_students, present, violation_count, stranger_count, start_time)
        return

    today    = date.today().strftime("%d/%m/%Y")
    absent   = total_students - present
    end_ts   = datetime.now().strftime("%H:%M:%S")
    start_ts = start_time.strftime("%H:%M:%S")
    row = [today, total_students, present, absent,
           violation_count, stranger_count, start_ts, end_ts]
    try:
        sheet_sum.append_row(row, value_input_option="RAW")
        print(f"[OK] Da ghi tong ket ngay {today} len sheet '{SHEET_SUMMARY}'.")
    except Exception as e:
        print(f"[!!] Khong ghi duoc tong ket: {e}")


# =============================================================================
# Vong lap chinh
# =============================================================================
def run():
    print("=" * 60)
    print("  HE THONG DIEM DANH STEM v5.0 Pro")
    print("  YuNet Face Detection + SFace Recognition + MOT + Anti-Spoof")
    print("  Smart Best-Shot Capture + Async I/O Worker Queue")
    print("=" * 60)

    start_time = datetime.now()

    sheet_log, sheet_stu, sheet_vio, sheet_sum = connect_sheets()
    students = load_students(sheet_stu)
    print(f"[OK] Da tai {len(students)} hoc sinh.\n")

    conn      = get_db()
    count_map = load_today_log(sheet_log)
    print(f"[OK] Cache log: {sum(count_map.values())} ban ghi hom nay.\n")

    net_checker = NetworkChecker(check_interval=10)

    print("[FACE] Dang khoi tao OpenCV DNN YuNet + SFace Engine (v5.0 Pro)...")
    face_eng = FaceEngine(students)
    print()

<<<<<<< HEAD
=======
    # [v5.0] Khoi tao Async AI Worker Pipeline
>>>>>>> ac4abce16ed9522215379031f144774db664083f
    face_worker = AsyncFaceWorker(face_eng) if ASYNC_WORKER_ENABLE else None
    if face_worker:
        print("[AI PIPELINE] Da kich hoat AsyncFaceWorker (Xu ly nhan dien nen 30+ FPS)")

<<<<<<< HEAD
=======
    # [v4] Khoi tao module kiem tra trang phuc (khong lam sap he thong
    # neu thieu model/thu vien — chi tat tinh nang nay)
>>>>>>> ac4abce16ed9522215379031f144774db664083f
    uniform_checker = None
    uniform_enabled = UNIFORM_CHECK_ENABLE and UNIFORM_LIB_OK
    if uniform_enabled:
        print("[UNIFORM] Dang khoi tao kiem tra trang phuc (HOG + AI/HSV)...")
        try:
            uniform_checker = UniformChecker(use_person_detector=True)
            print(f"[UNIFORM] Quy dinh hom nay: {UniformChecker.get_today_rule_display()}")
        except Exception as e:
            print(f"[UNIFORM] Loi khoi tao, tat tinh nang trang phuc: {e}")
            uniform_enabled = False
        print()

<<<<<<< HEAD
=======
    # [v6] Khoi tao Multi-Object Tracker + Spatial Fusion (theo doi 3-8
    # nguoi cung luc, gan QR/mat/trang phuc dung track_id theo toa do).
    # Tai su dung PersonDetector cua UniformChecker neu co san de khong
    # phai nap HOG SVM 2 lan; neu khong thi tao rieng 1 PersonDetector.
>>>>>>> ac4abce16ed9522215379031f144774db664083f
    mot_tracker      = None
    mot_person_det   = None
    mot_enabled      = MOT_ENABLE and MOT_LIB_OK
    if mot_enabled:
        print("[MOT] Dang khoi tao Multi-Object Tracker (IoU + Centroid)...")
        try:
            mot_tracker = MultiObjectTracker(
                max_disappeared=MOT_MAX_DISAPPEARED,
                iou_threshold=MOT_IOU_THRESHOLD,
                max_centroid_dist=MOT_MAX_CENTROID_DIST,
                max_tracks=MOT_MAX_TRACKS,
            )
            if uniform_enabled and uniform_checker.person_detector is not None:
                mot_person_det = uniform_checker.person_detector
            else:
                mot_person_det = PersonDetector(use_face_fallback=True, verbose=False)
            print(f"[MOT] San sang theo doi toi da {MOT_MAX_TRACKS} nguoi cung luc.")
        except Exception as e:
            print(f"[MOT] Loi khoi tao, tat tinh nang theo doi da nguoi: {e}")
            mot_enabled = False
        print()

<<<<<<< HEAD
    anti_spoof_detector = None
    if SPOOF_LIB_OK:
        try:
            anti_spoof_detector = AntiSpoofingDetector()
            print("[ANTI-SPOOF] AntiSpoofingDetector (Multi-factor Liveness Check) da san sang.")
        except Exception as e:
            print(f"[ANTI-SPOOF] Loi khoi tao AntiSpoofingDetector: {e}")
        print()

    smart_capture = None
    if SMART_CAP_LIB_OK:
        try:
            smart_capture = SmartCaptureEngine()
            print("[SMART CAPTURE] SmartCaptureEngine (Best-Shot + Watermark) da san sang.")
        except Exception as e:
            print(f"[SMART CAPTURE] Loi khoi tao SmartCaptureEngine: {e}")
        print()

    global bg_logger
    if ASYNC_LOG_LIB_OK:
        try:
            bg_logger = BackgroundLogger(sheet_log, sheet_vio, sheet_sum, conn, net_checker)
        except Exception as e:
            print(f"[ASYNC LOG] Loi khoi tao BackgroundLogger: {e}")

    fps_counter = FPSCounter()
    _start_stream_server()

=======
    # Mo camera
>>>>>>> ac4abce16ed9522215379031f144774db664083f
    if ASYNC_CAMERA_ENABLE:
        print(f"[CAMERA] Khoi chay ThreadedCamera doc lap -> {CAMERA_INDEX}")
        cap = ThreadedCamera(CAMERA_INDEX, width=1280, height=720)
    else:
        cap = cv2.VideoCapture(CAMERA_INDEX)
        if not cap.isOpened():
            print(f"[!!] Khong mo duoc camera (index={CAMERA_INDEX}).")
            sys.exit(1)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        cap.set(cv2.CAP_PROP_BUFFERSIZE,   1)

<<<<<<< HEAD
=======
    # Cau hinh cua so hien thi chiem 3/4 man hinh va can giua
>>>>>>> ac4abce16ed9522215379031f144774db664083f
    WINDOW_TITLE = "He Thong Diem Danh  v5.0 Pro"
    cv2.namedWindow(WINDOW_TITLE, cv2.WINDOW_NORMAL)
    try:
        import ctypes
        user32 = ctypes.windll.user32
        user32.SetProcessDPIAware()
        screen_w = user32.GetSystemMetrics(0)
        screen_h = user32.GetSystemMetrics(1)
    except Exception:
        screen_w, screen_h = 1920, 1080

    win_w = int(screen_w * 0.75)
    win_h = int(screen_h * 0.75)
    win_x = max(0, int((screen_w - win_w) / 2))
    win_y = max(0, int((screen_h - win_h) / 2))

    cv2.resizeWindow(WINDOW_TITLE, win_w, win_h)
    cv2.moveWindow(WINDOW_TITLE, win_x, win_y)

    print("=" * 60)
    print("  CAMERA SAN SANG (v5.0 Pro)")
    print("  QR      : Quet the -> diem danh tu dong")
    print("  FACE    : OpenCV DNN YuNet (5ms Detection)")
    print("            OpenCV DNN SFace (15ms Recognition)")
    print("            Phat hien nguoi la / sai the tu dong")
    if uniform_enabled:
        print("  TRANG PHUC : Kiem tra tu dong theo quy dinh tung ngay")
        print("               (SAI/KHONG RO se tu chup anh + ghi PhamLoi)")
    else:
        print("  TRANG PHUC : [TAT] (thieu model hoac bi tat trong config.py)")
    if mot_enabled:
        print(f"  MOT (v6)   : Theo doi toi da {MOT_MAX_TRACKS} nguoi cung luc (IoU+Centroid)")
        print("               Spatial Fusion: QR/Mat/Trang phuc gan dung track_id")
    else:
        print("  MOT (v6)   : [TAT] (thieu tracker.py hoac bi tat trong config.py)")
    print("  Phim    : Q/ESC=Thoat  S=Thong ke  R=Reload")
    print("            P=Pause mat  A=Them mat live  U=Bat/tat trang phuc")
    print("            T=Bat/tat khung debug track_id (MOT)")
    print("=" * 60)

    cooldown_map    = {}
    vio_cooldown    = {}
    recently_scan   = {}
    last_results    = {}
    fast_locations  = []
    face_results    = []

    VERIFY_WINDOW   = 15
    pending_verify  = {}

    banner_msg   = ""
    banner_color = (0, 220, 80)
    banner_end   = 0.0
    face_paused  = False

    violation_count = 0
    stranger_count  = 0
    last_sync_time  = time.time()

    uniform_paused       = False
    uniform_cooldown     = {}
    uniform_fail_count   = 0
    uniform_unclear_count = 0
    last_uniform_result  = None

<<<<<<< HEAD
    mot_draw_debug        = MOT_DRAW_TRACKS
    mot_attendance_cool   = {}

    recent_faces     = []
    IDENTITY_TIMEOUT = 5.0
=======
    # [v6] Multi-Object Tracking
    mot_draw_debug        = MOT_DRAW_TRACKS
    mot_attendance_cool   = {}    # {track_id: last_commit_ts} — chong commit lap

    # [fix] Truoc day dung 1 bien current_identity = "mat nhan dien gan nhat"
    # de gan cho MOI ket qua trang phuc -> sai neu 2 hoc sinh dung gan nhau
    # (gan nham nguoi). Nay giu 1 danh sach ngan cac mat da nhan duoc kem
    # toa do, va CHI gan danh tinh cho ket qua trang phuc neu tam khuon mat
    # do thuc su nam trong (hoac gan) body_box dang duoc cham diem.
    recent_faces     = []   # [{"sid","name","location":(top,right,bottom,left),"ts"}]
    IDENTITY_TIMEOUT = 5.0  # Giay — mat nhan dien qua cu se khong con duoc doi chieu
>>>>>>> ac4abce16ed9522215379031f144774db664083f

    def _face_center_in_box(location, box, margin_ratio: float = 0.35) -> bool:
        if box is None:
            return False
        top, right, bottom, left = location
        cx, cy = (left + right) / 2.0, (top + bottom) / 2.0
        x, y, w, h = box
        mx, my = w * margin_ratio, h * margin_ratio
        return (x - mx) <= cx <= (x + w + mx) and (y - my) <= cy <= (y + h + my)

    frame_count    = 0
    cam_fail_count = 0
    MAX_CAM_FAILS  = 30

    while True:
        ret, frame = cap.read()
        if not ret:
            cam_fail_count += 1
            if cam_fail_count >= MAX_CAM_FAILS:
                print(f"\n[!!] Camera mat ket noi sau {MAX_CAM_FAILS} lan. Thoat.")
                break
            time.sleep(0.05)
            continue
        cam_fail_count = 0

        now        = time.time()
        frame_count += 1

        if frame_count % 300 == 0:
            cutoff       = now - 600
            recently_scan = {k: v for k, v in recently_scan.items() if v > cutoff}
            if len(last_results) > 10:
                for k in list(last_results.keys())[:-10]:
                    del last_results[k]

        if net_checker.is_online and (now - last_sync_time) > AUTO_SYNC_INTERVAL:
            last_sync_time = now
            if bg_logger is not None:
                bg_logger.trigger_sync_async()

        if mot_enabled and frame_count % MOT_DETECT_INTERVAL == 0:
            try:
                mot_detections = mot_person_det.detect(frame)
                mot_tracker.update([d["body_box"] for d in mot_detections])
            except Exception as e:
                print(f"[MOT] Loi cap nhat tracker: {e}")

<<<<<<< HEAD
=======
        # =====================================================================
        # BUOC 0: MOT — CAP NHAT MULTI-OBJECT TRACKER (v6)
        # =====================================================================
        # Chay HOG PersonDetector moi MOT_DETECT_INTERVAL frame de tim body_box
        # cua tat ca nguoi trong khung hinh, roi cap nhat tracker de duy tri
        # track_id on dinh cho tung nguoi (phuc vu Spatial Fusion o Buoc 1/2/2C).
        if mot_enabled and frame_count % MOT_DETECT_INTERVAL == 0:
            try:
                mot_detections = mot_person_det.detect(frame)
                mot_tracker.update([d["body_box"] for d in mot_detections])
            except Exception as e:
                print(f"[MOT] Loi cap nhat tracker: {e}")

        # =====================================================================
        # BUOC 1: QUET QR CODE
        # =====================================================================
>>>>>>> ac4abce16ed9522215379031f144774db664083f
        decoded = pyzbar.decode(frame)

        for obj in decoded:
            raw = obj.data.decode("utf-8", errors="replace").strip()

            if now - cooldown_map.get(raw, 0) < COOLDOWN_SECONDS:
                continue
            cooldown_map[raw] = now

            name = find_student(students, raw)
            if name is None:
                beep_error()
                last_results[raw] = {"text": raw, "status": "Khong tim thay",
                                     "name": "???", "ok": False}
                banner_msg   = f"The khong hop le: {raw[:20]}"
                banner_color = (0, 0, 200)
                banner_end   = now + BANNER_DURATION
                continue

<<<<<<< HEAD
=======
            # [v6 Spatial Fusion] Gan the QR vua quet vao dung track_id
            # (nguoi) theo toa do — de UniformChecker + HUD biet chinh xac
            # LA AI trong so 3-8 nguoi dang dung truoc camera da quet the.
>>>>>>> ac4abce16ed9522215379031f144774db664083f
            if mot_enabled and mot_tracker is not None:
                qr_track = mot_tracker.find_track_for_qr(obj.rect)
                if qr_track is not None:
                    mot_tracker.link_qr(qr_track, raw, name)

<<<<<<< HEAD
=======
            # Tinh trang (Vao/Ra) dua tren count_map HIEN TAI (chua cap nhat)
>>>>>>> ac4abce16ed9522215379031f144774db664083f
            status = get_status_cache(count_map, raw)
            ts     = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

            pending_verify[raw] = {
                "scan_time": now,
                "name":      name,
                "ts":        ts,
                "status":    status,
                "batch_row": [ts, raw, name, status],
            }
            print(f"  [XAC MINH] Da quet the: {raw} ({name}) - Dang cho nhan dien mat...")
            beep_success()

            last_results[raw] = {"text": raw, "status": status,
                                  "name": name, "ok": True}

            status_vn    = "VAO" if status == "Vao" else "RA"
            banner_msg   = f"{status_vn}: {name} | Huong mat vao camera..."
            banner_color = (0, 200, 80) if status == "Vao" else (0, 160, 255)
            banner_end   = now + VERIFY_WINDOW

        if face_worker is not None and not face_paused:
            face_worker.submit_frame(frame)
            fast_locations, face_results, ai_latency = face_worker.get_results()
        else:
            fast_locations = face_eng.detect_locations(frame)
            if not face_paused and frame_count % FACE_SKIP_FRAMES == 0:
                face_results = face_eng.recognize(frame)

<<<<<<< HEAD
        if not face_paused and face_results:

=======
        # =====================================================================
        # BUOC 2: PHAT HIEN & NHAN DIEN KHUON MAT (YuNet + SFace v5.0)
        # =====================================================================
        if face_worker is not None and not face_paused:
            face_worker.submit_frame(frame)
            fast_locations, face_results, ai_latency = face_worker.get_results()
        else:
            fast_locations = face_eng.detect_locations(frame)
            if not face_paused and frame_count % FACE_SKIP_FRAMES == 0:
                face_results = face_eng.recognize(frame)

        if not face_paused and face_results:

            # [v6 Spatial Fusion] Gan tung khuon mat phat hien duoc vao dung
            # track_id (than nguoi) theo toa do bounding box — day la co che
            # chinh giup he thong khong nham lan danh tinh khi nhieu hoc sinh
            # (3-8 nguoi) dung gan nhau trong cung 1 khung hinh.
>>>>>>> ac4abce16ed9522215379031f144774db664083f
            if mot_enabled and mot_tracker is not None:
                for fr in face_results:
                    face_track = mot_tracker.find_track_for_face(fr["location"])
                    if face_track is not None:
                        mot_tracker.link_face(
                            face_track, fr.get("student_id"),
                            fr.get("name"), fr["location"]
                        )

            for fr in face_results:
                if fr.get("student_id") and fr.get("status") != "stranger":
                    recent_faces.append({
                        "sid": fr["student_id"], "name": fr["name"],
                        "location": fr["location"], "ts": now,
                    })
            if recent_faces:
                recent_faces = [f for f in recent_faces if now - f["ts"] <= IDENTITY_TIMEOUT]

            grace_ids = {
                sid for sid, t in recently_scan.items()
                if (now - t) < FACE_GRACE_SECONDS
            }

            expired = {
                k: v for k, v in pending_verify.items()
                if (now - v["scan_time"]) >= VERIFY_WINDOW
            }
            for card_id, entry in expired.items():
                print(f"  [HUY] The '{card_id}' ({entry['name']}) het {VERIFY_WINDOW}s, khong nhan dien duoc mat -> HUY GHI NHAN")
                banner_msg   = f"[HUY] {entry['name']}: Khong xac minh duoc mat!"
                banner_color = (0, 100, 200)
                banner_end   = now + BANNER_DURATION
            pending_verify = {
                k: v for k, v in pending_verify.items()
                if (now - v["scan_time"]) < VERIFY_WINDOW
            }

            for fr in face_results:
                sid    = fr["student_id"]
                name   = fr["name"]
                status = fr["status"]
                loc    = fr["location"]

                if SPOOF_LIB_OK and anti_spoof_detector is not None and loc is not None:
                    liveness = anti_spoof_detector.check_liveness(frame, loc)
                    if not liveness["is_real"]:
                        trk_spoof = mot_tracker.find_track_for_face(loc) if (mot_enabled and mot_tracker) else None
                        if trk_spoof:
                            mot_tracker.link_spoof(trk_spoof, True, liveness["status"])

                        key_spoof = f"SPOOF_{sid if sid else 'UNKNOWN'}"
                        if now - vio_cooldown.get(key_spoof, 0) >= VIOLATION_COOLDOWN:
                            vio_cooldown[key_spoof] = now
                            violation_count += 1
                            target_info = {
                                "track_id": trk_spoof.id if trk_spoof else "?",
                                "name": name if name else "Gia mao",
                                "student_id": sid if sid else "SPOOF",
                                "uniform_status": trk_spoof.uniform_status if trk_spoof else "N/A",
                                "spoof_status": liveness["status"],
                                "is_violation": True,
                                "violation_label": f"LOI: GIA MAO ({liveness['status']})"
                            }
                            if smart_capture is not None:
                                portrait_p, scene_p = smart_capture.capture_best_shot(
                                    frame, loc, trk_spoof.body_box if trk_spoof else None,
                                    target_info, violation_type=f"LOI_GIA_MAO_{liveness['status']}"
                                )
                                path = scene_p
                            else:
                                target_frame = PersonDetector.draw_target_boxes(
                                    frame, trk_spoof.body_box if trk_spoof else None,
                                    loc, target_info, force_red=True
                                ) if PersonDetector is not None else frame.copy()
                                path = face_eng.capture_violation(target_frame, sid if sid else "SPOOF", name if name else "Khong ro", reason=liveness['message'])

                            if path:
                                log_violation(sheet_vio, conn, sid if sid else "SPOOF", name if name else "Nguoi dung gia mao", path, reason=liveness["message"])
                            beep_error()
                            banner_msg   = f"[CANH BAO GIAN LAN] {name}: {liveness['message']}"
                            banner_color = (0, 0, 255)
                            banner_end   = now + BANNER_DURATION * 2
                        continue

                if sid and pending_verify:
                    matched_card = None
                    for card_id, entry in list(pending_verify.items()):
                        if card_id.strip().upper() == sid.strip().upper():
                            matched_card = card_id
                            break

                    if matched_card:
                        entry = pending_verify.pop(matched_card)
                        count_map[matched_card] = count_map.get(matched_card, 0) + 1
                        flush_qr_batch(sheet_log, conn, [entry["batch_row"]])
                        recently_scan[matched_card] = now
                        print_log(entry["ts"], matched_card, entry["name"], entry["status"])
                        print(f"  [KHOP] The '{matched_card}' - Mat '{sid}' ({name}) -> XAC NHAN DIEM DANH")
                        banner_msg   = f"[OK] KHOP: {name} ({matched_card})"
                        banner_color = (0, 220, 80)
                        banner_end   = now + BANNER_DURATION * 1.5

<<<<<<< HEAD
=======
                        # [v6 Spatial Fusion] Danh dau DOC LAP cho dung track_id
                        # (than nguoi) vua duoc xac nhan diem danh — cho phep
                        # nhieu hoc sinh (3-8 nguoi) diem danh dong thoi ma
                        # khong anh huong lan nhau, vi moi track giu trang
                        # thai rieng. Cooldown MOT_ATTENDANCE_COOLDOWN tranh
                        # gan lai attendance_done lien tuc cho cung 1 track.
>>>>>>> ac4abce16ed9522215379031f144774db664083f
                        if mot_enabled and mot_tracker is not None:
                            commit_track = mot_tracker.find_track_for_face(fr["location"])
                            if commit_track is not None:
                                last_commit = mot_attendance_cool.get(commit_track.id, 0)
                                if now - last_commit >= MOT_ATTENDANCE_COOLDOWN:
                                    mot_attendance_cool[commit_track.id] = now
                                    commit_track.attendance_done = True
                                    commit_track.status_time = now

                    else:
                        for card_id, entry in list(pending_verify.items()):
                            card_name = entry["name"]
                            key_mismatch = f"MISMATCH_{card_id}"
                            if now - vio_cooldown.get(key_mismatch, 0) < VIOLATION_COOLDOWN:
                                continue
                            vio_cooldown[key_mismatch] = now
                            violation_count += 1
                            pending_verify.pop(card_id, None)
                            print(f"  [GIAN LAN] The '{card_id}' ({card_name}) - Mat '{sid}' ({name}) -> KHONG KHOP! HUY GHI NHAN CA 2")
                            path = face_eng.capture_violation(
                                frame.copy(), card_id, card_name,
                                reason=f"GIAN LAN: The={card_id} Mat={sid}"
                            )
                            if path:
                                log_violation(
                                    sheet_vio, conn, card_id, card_name, path,
                                    reason=f"Gian lan: the {card_id} nhung mat {sid} ({name})"
                                )
                            beep_error()
                            banner_msg   = f"[!!] KHONG KHOP: The={card_id} / Mat={sid} -> HUY"
                            banner_color = (0, 0, 220)
                            banner_end   = now + BANNER_DURATION * 2
                            break

                if status == "warn" and sid not in grace_ids:
                    if now - vio_cooldown.get(sid, 0) < VIOLATION_COOLDOWN:
                        continue
                    vio_cooldown[sid] = now
                    violation_count  += 1
                    path = face_eng.capture_violation(
                        frame.copy(), sid, name, reason="CHUA QUET THE"
                    )
                    if path:
                        log_violation(sheet_vio, conn, sid, name, path,
                                      reason="Chua quet the")
                        beep_error()
                        banner_msg   = f"CANH BAO: {name} chua quet the!"
                        banner_color = (0, 60, 230)
                        banner_end   = now + BANNER_DURATION * 1.5

                elif status == "stranger":
                    key_stranger = f"STRANGER_{int(now/VIOLATION_COOLDOWN)}"
                    if now - vio_cooldown.get(key_stranger, 0) < VIOLATION_COOLDOWN:
                        continue
                    vio_cooldown[key_stranger] = now
                    stranger_count += 1
                    path = face_eng.capture_violation(
                        frame.copy(), "STRANGER", "Nguoi la", reason="NGUOI LA"
                    )
                    if path:
                        log_violation(sheet_vio, conn, "STRANGER", "Nguoi la", path,
                                      reason="Nguoi la - khong trong danh sach")
                        beep_error()
                        banner_msg   = "CANH BAO: Phat hien nguoi la!"
                        banner_color = (0, 0, 200)
                        banner_end   = now + BANNER_DURATION * 1.5

<<<<<<< HEAD
        def _handle_uniform_result(uni_result, sid_u, name_u, cooldown_key, track_obj=None):
            """Xu ly 1 ket qua kiem tra trang phuc — Smart Best-Shot Dual Capture voi Target Bounding Box & Watermark."""
=======
        # =====================================================================
        # BUOC 2C: KIEM TRA TRANG PHUC [v4] — HOG + AI TFLite / HSV Color
        # [v6] Khi MOT bat: cham DOC LAP tren TUNG track dang active (3-8
        # nguoi cung luc) thay vi chi cham 1 nguoi dau tien phat hien duoc.
        # =====================================================================
        def _handle_uniform_result(uni_result, sid_u, name_u, cooldown_key):
            """Xu ly 1 ket qua kiem tra trang phuc (dung chung cho ca 2 che
            do MOT-bat va MOT-tat) — cap nhat dem + banner + ghi vi pham."""
>>>>>>> ac4abce16ed9522215379031f144774db664083f
            nonlocal uniform_fail_count, uniform_unclear_count
            nonlocal banner_msg, banner_color, banner_end

            u_status = uni_result["status"]
<<<<<<< HEAD
            if u_status in ("FAIL", "UNCLEAR"):
                vio_tag = f"UNIFORM_{u_status}"
                if track_obj is not None and hasattr(track_obj, "captured_violations") and vio_tag in track_obj.captured_violations:
                    return

                key = f"UNIFORM_{u_status}_{cooldown_key}"
                if now - uniform_cooldown.get(key, 0) >= UNIFORM_VIOLATION_COOLDOWN:
                    uniform_cooldown[key] = now
                    if u_status == "FAIL":
                        uniform_fail_count += 1
                    else:
                        uniform_unclear_count += 1

                    label_info = {
                        "track_id": getattr(track_obj, "id", "?"),
                        "name": name_u,
                        "student_id": sid_u,
                        "uniform_status": u_status,
                        "spoof_status": getattr(track_obj, "spoof_status", "REAL"),
                        "confidence": uni_result.get("confidence", None),
                        "is_violation": True,
                        "violation_label": f"LOI: {uni_result['message']}"
                    }

                    if smart_capture is not None:
                        portrait_p, scene_p = smart_capture.capture_best_shot(
                            frame,
                            getattr(track_obj, "face_location", None),
                            getattr(track_obj, "body_box", None),
                            label_info,
                            violation_type=f"LOI: {uni_result['message']}"
                        )
                        path = scene_p
                    else:
                        target_frame = PersonDetector.draw_target_boxes(
                            frame,
                            getattr(track_obj, "body_box", None),
                            getattr(track_obj, "face_location", None),
                            label_info,
                            force_red=True
                        ) if PersonDetector is not None else frame.copy()
                        path = face_eng.capture_violation(target_frame, sid_u, name_u, reason=uni_result['message'])

                    if track_obj is not None and hasattr(track_obj, "captured_violations"):
                        track_obj.captured_violations.add(vio_tag)

=======
            if u_status == "FAIL":
                key = f"UNIFORM_FAIL_{cooldown_key}"
                if now - uniform_cooldown.get(key, 0) >= UNIFORM_VIOLATION_COOLDOWN:
                    uniform_cooldown[key] = now
                    uniform_fail_count += 1
                    path = face_eng.capture_violation(
                        frame.copy(), sid_u, name_u,
                        reason=f"SAI TRANG PHUC: {uni_result['message']}"
                    )
>>>>>>> ac4abce16ed9522215379031f144774db664083f
                    if path:
                        log_violation(
                            sheet_vio, conn, sid_u, name_u, path,
                            reason=f"Trang phuc ({uni_result['rule']}): {uni_result['message']}"
                        )
                    beep_error()
                    banner_msg   = f"[TRANG PHUC] {name_u}: {uni_result['message']}"
<<<<<<< HEAD
                    banner_color = COLOR_FAIL if u_status == "FAIL" else COLOR_UNCLEAR
                    banner_end   = now + BANNER_DURATION * 1.5

=======
                    banner_color = COLOR_FAIL
                    banner_end   = now + BANNER_DURATION * 1.5

            elif u_status == "UNCLEAR":
                key = f"UNIFORM_UNCLEAR_{cooldown_key}"
                if now - uniform_cooldown.get(key, 0) >= UNIFORM_VIOLATION_COOLDOWN:
                    uniform_cooldown[key] = now
                    uniform_unclear_count += 1
                    path = face_eng.capture_violation(
                        frame.copy(), sid_u, name_u,
                        reason=f"TRANG PHUC KHONG RO: {uni_result['message']}"
                    )
                    if path:
                        log_violation(
                            sheet_vio, conn, sid_u, name_u, path,
                            reason=f"Can kiem tra thu cong: {uni_result['message']}"
                        )
                    banner_msg   = f"[TRANG PHUC] {name_u}: Can kiem tra lai"
                    banner_color = COLOR_UNCLEAR
                    banner_end   = now + BANNER_DURATION
            # OK / SKIP: khong ghi log, chi hien thi tren HUD

>>>>>>> ac4abce16ed9522215379031f144774db664083f
        if (uniform_enabled and not uniform_paused
                and frame_count % UNIFORM_CHECK_INTERVAL == 0):
            try:
                if mot_enabled and mot_tracker is not None and mot_tracker.count() > 0:
<<<<<<< HEAD
                    track_results = uniform_checker.predict_tracks(frame, mot_tracker.tracks, frame_count, UNIFORM_CHECK_INTERVAL)
                    for trk_id, uni_result in track_results.items():
                        last_uniform_result = uni_result
                        trk = mot_tracker.get_track(trk_id)
                        sid_u  = trk.student_id if (trk and trk.student_id) else f"TRACK{trk_id}"
                        name_u = trk.name if (trk and trk.name) else f"Nguoi #{trk_id} (chua xac dinh danh tinh)"
                        cooldown_key = sid_u

                        _handle_uniform_result(uni_result, sid_u, name_u, cooldown_key, track_obj=trk)
                else:
                    detections = uniform_checker.get_body_boxes(frame)
                    body_box   = detections[0]["body_box"] if detections else None
                    uni_result = uniform_checker.predict(frame, body_box=body_box)
                    last_uniform_result = uni_result

                    recent_faces = [f for f in recent_faces if now - f["ts"] <= IDENTITY_TIMEOUT]
                    matched = next(
                        (f for f in recent_faces if _face_center_in_box(f["location"], body_box)),
                        None
                    )
                    sid_u  = matched["sid"]  if matched else "UNKNOWN"
                    name_u = matched["name"] if matched else "Chua xac dinh danh tinh"

                    _handle_uniform_result(uni_result, sid_u, name_u, sid_u, track_obj=None)
=======
                    # ── [v6] MOT: cham TUNG track dang active, doc lap ──
                    active_tracks = mot_tracker.get_active_tracks()
                    for trk in active_tracks:
                        uni_result = uniform_checker.predict(frame, body_box=trk.body_box)
                        last_uniform_result = uni_result  # ket qua gan nhat de ve HUD don gian

                        mot_tracker.link_uniform(trk, uni_result["status"])

                        sid_u  = trk.student_id if trk.student_id else f"TRACK{trk.id}"
                        name_u = trk.name if trk.name else f"Nguoi #{trk.id} (chua xac dinh danh tinh)"
                        cooldown_key = trk.student_id if trk.student_id else f"TRACK{trk.id}"

                        _handle_uniform_result(uni_result, sid_u, name_u, cooldown_key)
                else:
                    # ── Fallback: khong co MOT -> cham 1 nguoi dau tien (hanh vi cu) ──
                    detections = uniform_checker.get_body_boxes(frame)
                    body_box   = detections[0]["body_box"] if detections else None
                    uni_result = uniform_checker.predict(frame, body_box=body_box)
                    last_uniform_result = uni_result

                    # [fix] Chi gan danh tinh neu co khuon mat THUC SU nam trong
                    # body_box dang duoc cham trang phuc (tranh gan nham khi 2
                    # hoc sinh dung gan nhau trong khung hinh).
                    recent_faces = [f for f in recent_faces if now - f["ts"] <= IDENTITY_TIMEOUT]
                    matched = next(
                        (f for f in recent_faces if _face_center_in_box(f["location"], body_box)),
                        None
                    )
                    sid_u  = matched["sid"]  if matched else "UNKNOWN"
                    name_u = matched["name"] if matched else "Chua xac dinh danh tinh"

                    _handle_uniform_result(uni_result, sid_u, name_u, sid_u)
>>>>>>> ac4abce16ed9522215379031f144774db664083f
            except Exception as e:
                print(f"[UNIFORM] Loi khi kiem tra: {e}")

        result_display = {"text": "", "status": "", "name": "", "ok": True}
        if last_results:
            result_display = list(last_results.values())[-1]

        frame = draw_overlay(frame, decoded, result_display)

        grace_ids_draw = {
            sid for sid, t in recently_scan.items()
            if (now - t) < FACE_GRACE_SECONDS
        }
        frame = face_eng.draw_overlay(frame, fast_locations, face_results, grace_ids_draw)

<<<<<<< HEAD
        if mot_enabled and mot_tracker is not None:
            for trk in mot_tracker.get_active_tracks():
                trk_info = {
                    "track_id": trk.id,
                    "name": trk.name if trk.name else "Nguoi dung",
                    "student_id": trk.student_id if trk.student_id else "",
                    "uniform_status": trk.uniform_status if trk.uniform_status else "CHUA_CHECK",
                    "spoof_status": trk.spoof_status if trk.spoof_status else "REAL",
                    "is_stranger": trk.is_stranger,
                    "qr_scanned": trk.qr_scanned,
                    "face_matched": trk.face_matched,
                }
                frame = PersonDetector.draw_target_boxes(frame, trk.body_box, trk.face_location, trk_info) if PersonDetector is not None else frame

        real_fps = fps_counter.update()
        frame = draw_clock(frame, fps=real_fps)
        mot_cnt = mot_tracker.count() if (mot_enabled and mot_tracker is not None) else 0
        frame = draw_stats(frame, count_map, len(students), violation_count=violation_count, mot_count=mot_cnt)
        _push_stream_frame(frame)
=======
        # [v6] Ve khung debug Multi-Object Tracking (track_id + trang thai
        # QR/mat/trang phuc doc lap cua tung nguoi) — bat/tat bang phim T
        if mot_enabled and mot_draw_debug and mot_tracker is not None:
            frame = mot_tracker.draw_tracks(frame)

        # [v2] HUD
        frame = draw_clock(frame)
        frame = draw_stats(frame, count_map, len(students))
>>>>>>> ac4abce16ed9522215379031f144774db664083f

        if now < banner_end and banner_msg:
            alpha = min(1.0, (banner_end - now) / 0.5)
            frame = draw_banner(frame, banner_msg, banner_color, alpha)

        h_f, w_f = frame.shape[:2]
        if face_paused:
            cv2.putText(frame, "[P] Nhan dien mat: TAM DUNG",
                        (10, h_f - 95),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 200, 255), 1)

        net_label = "[ONLINE]" if net_checker.is_online else "[OFFLINE - Luu cuc bo]"
        net_color = (0, 200, 80) if net_checker.is_online else (0, 100, 255)
        cv2.putText(frame, net_label,
                    (w_f - 260, h_f - 85),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.42, net_color, 1)

        n_haar = len(fast_locations)
        n_recg = len(face_results)
        n_qr   = len(decoded)
        n_mot = mot_tracker.count() if (mot_enabled and mot_tracker is not None) else 0
        cv2.putText(frame,
<<<<<<< HEAD
                    f"FPS:{real_fps:.1f}  Haar:{n_haar}  Nhan:{n_recg}  QR:{n_qr}  Nguoi la:{stranger_count}"
                    f"  AoSai:{uniform_fail_count}  KhongRo:{uniform_unclear_count}"
                    f"  MOT:{mot_cnt}",
=======
                    f"Haar:{n_haar}  Nhan:{n_recg}  QR:{n_qr}  Nguoi la:{stranger_count}"
                    f"  AoSai:{uniform_fail_count}  KhongRo:{uniform_unclear_count}"
                    f"  MOT:{n_mot}",
>>>>>>> ac4abce16ed9522215379031f144774db664083f
                    (10, h_f - 58),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1)

        if not uniform_enabled:
            cv2.putText(frame, "[TRANG PHUC: KHONG KHA DUNG]", (10, 90),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (140, 140, 140), 1)
        elif last_uniform_result is not None:
            frame = uniform_checker.draw_result(frame, last_uniform_result, position=(10, 90))
            if uniform_paused:
                cv2.putText(frame, "[U] TAM DUNG", (10, 130),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 200, 255), 1)

        cv2.imshow("He Thong Diem Danh  v5.0 Pro", frame)

        key = cv2.waitKey(1) & 0xFF

        if key == ord("q") or key == 27:
            break

        elif key == ord("s"):
            present = sum(1 for c in count_map.values() if c % 2 == 1)
            print("\n" + "=" * 44)
            print(f"  THONG KE  {date.today().strftime('%d/%m/%Y')}")
            print(f"  Tong hoc sinh   : {len(students)}")
            print(f"  Co mat          : {present}")
            print(f"  Vang mat        : {len(students) - present}")
            print(f"  Vi pham (the)   : {violation_count}")
            print(f"  Nguoi la        : {stranger_count}")
            if uniform_enabled:
                print(f"  Sai trang phuc  : {uniform_fail_count}")
                print(f"  Trang phuc KR   : {uniform_unclear_count}")
                print(f"  Quy dinh hom nay: {UniformChecker.get_today_rule_display()}")
            if mot_enabled and mot_tracker is not None:
                print(f"  MOT dang track  : {mot_tracker.count()} nguoi")
                for trk in mot_tracker.get_active_tracks():
                    print(f"    - Track#{trk.id}: {trk.name or '???'} "
                          f"QR={trk.qr_scanned} Mat={trk.face_matched} "
                          f"AoQuan={trk.uniform_status} NguoiLa={trk.is_stranger}")
            print("=" * 44 + "\n")

        elif key == ord("u"):
            if not uniform_enabled:
                print("[UNIFORM] Khong the bat: thieu model/thu vien hoac da tat trong config.py.")
            else:
                uniform_paused = not uniform_paused
                print(f"[UNIFORM] {'TAM DUNG' if uniform_paused else 'TIEP TUC'} kiem tra trang phuc.")

        elif key == ord("t"):
            if not mot_enabled:
                print("[MOT] Khong the bat: thieu tracker.py/person_detector.py hoac da tat trong config.py.")
            else:
                mot_draw_debug = not mot_draw_debug
                print(f"[MOT] {'BAT' if mot_draw_debug else 'TAT'} hien thi khung debug track_id.")

        elif key == ord("r"):
            print("\n[RELOAD] Dang tai lai...")
            try:
                students  = load_students(sheet_stu)
                count_map = load_today_log(sheet_log)
                face_eng.students = students
                face_eng.reload()
                print(f"[RELOAD] Da tai {len(students)} hoc sinh.\n")
                banner_msg   = "Da tai lai danh sach!"
                banner_color = (0, 200, 80)
                banner_end   = now + BANNER_DURATION
            except Exception as e:
                print(f"[RELOAD] Loi: {e}\n")

        elif key == ord("p"):
            face_paused = not face_paused
            print(f"[FACE] {'TAM DUNG' if face_paused else 'TIEP TUC'} nhan dien mat.")

        elif key == ord("a"):
            sid_input = input("[ADD FACE] Nhap MaHS: ").strip().upper()
            if sid_input:
                if face_eng.add_face_live(frame.copy(), sid_input):
                    banner_msg   = f"Da them khuon mat: {sid_input}"
                    banner_color = (200, 180, 0)
                    banner_end   = now + BANNER_DURATION
                else:
                    banner_msg   = "Khong tim thay mat trong frame!"
                    banner_color = (0, 0, 200)
                    banner_end   = now + BANNER_DURATION

    write_daily_summary(sheet_sum, count_map, len(students),
                         violation_count, stranger_count, start_time)

    if bg_logger is not None:
        print("[SYNC] Dam bao tat ca log ngam da ghi xong...")
        bg_logger.shutdown()

    conn.close()
    cap.release()
    cv2.destroyAllWindows()

    print("\n" + "=" * 44)
    print("  TONG KET BUOI HOM NAY")
    print(f"  Vi pham the/nguoi la : {violation_count} the, {stranger_count} nguoi la")
    if uniform_enabled:
        print(f"  Sai trang phuc       : {uniform_fail_count}")
        print(f"  Trang phuc khong ro  : {uniform_unclear_count}")
    print("=" * 44)
    print("[OK] He thong da dong. Tam biet!")


if __name__ == "__main__":
    run()
