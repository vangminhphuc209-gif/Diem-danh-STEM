import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ── Database cuc bo (SQLite) --------------------------------------------------
DB_PATH = os.path.join(BASE_DIR, "data", "database.db")

# ── Google Sheets -------------------------------------------------------------
SPREADSHEET_NAME = "Diem Danh STEM"
SPREADSHEET_ID   = os.environ.get("STEM_SPREADSHEET_ID",
                                   "1CLE7GcJNAiJe1irURuCWzq9WaSPZJPLaoufW9lXythU")

SHEET_LOG        = "Log"
SHEET_STUDENTS   = "HocSinh"
SHEET_VIOLATIONS = "PhamLoi"
SHEET_SUMMARY    = "TongKet"        # Tong ket cuoi ngay

# [fix-security] KHONG hard-code ten file credentials trong code nua —
# file JSON cu (chua khoa Google that) tung bi commit len GitHub public va
# da phai thu hoi. Tu nay, duong dan file credentials PHAI duoc truyen qua
# bien moi truong STEM_CREDENTIALS_FILE, tro toi 1 file nam NGOAI thu muc
# du an (VD: C:\Users\<ban>\secrets\credentials.json) de khong bao gio bi
# commit nham len Git.
#
# Cach dat bien moi truong tren Windows (CMD), chay 1 lan roi dong lai mo lai:
#     setx STEM_CREDENTIALS_FILE "C:\Users\ADMIN\secrets\credentials.json"
# Hoac dat tam thoi cho phien lam viec hien tai:
#     set STEM_CREDENTIALS_FILE=C:\Users\ADMIN\secrets\credentials.json
CREDENTIALS_FILE = os.environ.get("STEM_CREDENTIALS_FILE", "")

if not CREDENTIALS_FILE:
    print("[CANH BAO] Chua dat bien moi truong STEM_CREDENTIALS_FILE.")
    print("            Xem huong dan trong config.py de biet cach dat.")
elif not os.path.isfile(CREDENTIALS_FILE):
    print(f"[CANH BAO] Khong tim thay file credentials tai: {CREDENTIALS_FILE}")
else:
    try:
        _inside_project = os.path.commonpath(
            [os.path.abspath(CREDENTIALS_FILE), BASE_DIR]
        ) == BASE_DIR
    except ValueError:
        _inside_project = False  # O khac o dia -> chac chan khong nam trong du an
    if _inside_project:
        print("[CANH BAO] File credentials dang nam BEN TRONG thu muc du an.")
        print("            Neu du an nay se push len GitHub, hay chuyen file ra")
        print("            ngoai thu muc du an de tranh lo khoa nhu truoc day.")

# ── Camera -------------------------------------------------------------------
CAMERA_INDEX = 0   # 0 = webcam mac dinh, 1 = ngoai, hoac URL IP cam http://192.168.1.38:4747/video

# ── Logic diem danh ----------------------------------------------------------
COOLDOWN_SECONDS = 5
# Cung 1 HS: camera 1 chieu (VAO/RA) khong ghi lai trong 10 phut; camera 2 chieu phai cach >= 60s moi doi chieu
REPEAT_SAME_DIRECTION_S = 600
MIN_TOGGLE_DIRECTION_S  = 60

# [v2] Offline buffer: luu SQLite khi Sheets loi, dong bo khi co mang
OFFLINE_MODE       = False
AUTO_SYNC_INTERVAL = 60   # giay

# ── Nhan dien khuon mat (v5.0 OpenCV DNN YuNet + SFace) ----------------------
MODELS_DIR     = os.path.join(BASE_DIR, "assets", "models")
YUNET_MODEL    = os.path.join(MODELS_DIR, "face_detection_yunet_2023mar.onnx")
SFACE_MODEL    = os.path.join(MODELS_DIR, "face_recognition_sface_2021dec.onnx")

# Ưu tiên thư mục data/faces (nơi backend đồng bộ dữ liệu eKYC Apple FaceID mới nhất)
_faces_dir = os.path.join(BASE_DIR, "data", "faces")
if os.path.isdir(_faces_dir) and any(os.path.splitext(f)[1].lower() in {".jpg", ".jpeg", ".png", ".webp"} for f in os.listdir(_faces_dir)):
    FACE_DB_PATH    = _faces_dir
    FACE_CACHE_PATH = os.path.join(BASE_DIR, "data", "faces_embeddings.npz")
else:
    FACE_DB_PATH    = os.path.join(BASE_DIR, "data", "stuface")
    FACE_CACHE_PATH = os.path.join(BASE_DIR, "data", "stuface_embeddings.npz")
VIOLATION_PATH = os.path.join(BASE_DIR, "data", "violations")

# ── Chế độ điểm danh & Lọc khuôn mặt ------------------------------------------
#   "AUTO"             : Điểm danh tự động linh hoạt (FaceID sinh trắc học & Thẻ QR)
#   "FACE_ONLY"        : Chỉ dùng khuôn mặt sinh trắc học FaceID
#   "2FACTOR_QR_FACE"  : Bắt buộc quét thẻ QR trước khi quét mặt
ATTENDANCE_MODE        = "AUTO"
MIN_FACE_SIZE          = 26     # [v6.2 Zero Blind-Spot] Kích thước tối thiểu (px) để nhận diện (từ 45 -> 26: bắt nét từ xa 4-5m và góc biên)
ANTI_SPOOF_ENABLE      = True   # Bật/tắt phát hiện gian lận liveness
STRANGER_ALERT_ENABLE  = True   # Bật/tắt cảnh báo người lạ
# Bộ lọc báo động giả "người lạ" (chỉ áp cho cảnh báo, không ảnh hưởng điểm danh) — xem stranger_filter.py
STRANGER_MIN_DET_SCORE = 0.80   # Điểm phát hiện mặt YuNet tối thiểu để coi là người lạ (vật thể nền thường < 0.8)
STRANGER_MIN_FACE_PX   = 48     # Mặt người lạ phải rộng >= 48px ...
STRANGER_MIN_FACE_RATIO = 0.025 # ... và >= 2.5% chiều rộng khung hình
STRANGER_MIN_PERSIST_S = 1.2    # Phải xuất hiện liên tục >= 1.2s và có di chuyển
STRANGER_STATIC_S      = 12.0   # Đứng yên quá 12s -> coi là vật thể nền
STRANGER_HOTSPOT_TTL_S = 1800.0 # Bỏ qua vị trí vật thể nền đó trong 30 phút

FACE_GRACE_SECONDS     = 30     # Grace window sau khi quet QR (giay)
YUNET_SCORE_THRESHOLD  = 0.40   # [v6.2 Zero Blind-Spot] Nguong phat hien mat YuNet (0.40: quet goc nghieng 30°-60°, cui dau, quay ngang)
YUNET_NMS_THRESHOLD    = 0.38   # [v6.2 Zero Blind-Spot] NMS threshold YuNet chong triet tieu hoc sinh di canh nhau
SFACE_COSINE_THRESHOLD = 0.50   # Nguong so khop SFace Cosine. Do tren 112 HS: 0.42 lam 94% mat bat ky vuot nguong cua 1 HS khac -> nhan nham
FACE_UNCERTAIN_MIN     = 0.42   # Diem >= muc nay nhung chua du chac -> 'dang xac minh' (khong diem danh, khong bao nguoi la)
FACE_TOP2_MARGIN = 0.15   # [chinh xac] Top-1 phai hon Top-2 >= 0.15 (do tren 238 nguoi: nguoi la bi gan ten 2.0% -> 1.1% moi khung)
FACE_CONFIRM_FRAMES    = 4      # So lan nhan dien LIEN TIEP cung 1 HS moi diem danh (2 qua it -> nhay ten lien tuc)
# ── Chế độ "chậm mà chắc" ----------------------------------------------------
# Chỉ đối chiếu danh tính khi khuôn mặt đủ chất lượng (mặt nhỏ/mờ/nghiêng -> "Đang xác minh")
RECOG_MIN_DET_SCORE    = 0.80   # Điểm phát hiện YuNet tối thiểu để so khớp (phát hiện/bám người vẫn dùng YUNET_SCORE_THRESHOLD)
RECOG_MIN_FACE_PX      = 36     # [xa-cong] Ha tu 48 -> 36px de HS di qua cong xa khong bi ket 'uncertain' (ket hop 1920px)
RECOG_MIN_SHARPNESS    = 35.0   # Độ nét (Laplacian) tối thiểu của mặt đã căn chỉnh
# Gom bằng chứng trong cửa sổ thời gian trước khi điểm danh (face_voter.py)
FACE_VOTE_WINDOW_S     = 4.0    # [chinh xac] Cua so truot (giay)
FACE_VOTE_MIN_HITS     = 4      # [xa-cong] Giam tu 5 -> 4 khung (khop LIVE_MIN_FRAMES=4) de HS di qua nhanh kip diem danh
FACE_VOTE_MIN_RATIO    = 0.90   # [chinh xac] HS do chiem >= 90% so lan co danh tinh (truoc 80%)
FACE_VOTE_MIN_RATIO_ALL = 0.60  # [chinh xac] HS do phai chiem >= 60% TONG so khung thay mat (ke ca khung 'khong ro')
FACE_VOTE_MIN_SPAN_S   = 0.6    # [xa-cong] Giam tu 0.8s -> 0.6s de HS di qua cong nhanh khong bi truot cua so
FACE_VOTE_MIN_MEAN     = 0.58   # [chinh xac] Diem TB >= 0.58 (truoc 0.55; HS that qua camera: trung vi 0.72)
FACE_TOLERANCE         = 0.45   # Fallback cho face_recognition cu (0.45 nghiem ngat hon 0.5)
VIOLATION_COOLDOWN     = 30     # Cooldown ghi vi pham (giay, da toi uu tu 60s)
CAPTURE_COOLDOWN       = 20     # Cooldown chup anh (giay, da toi uu tu 30s)

# [v5.0] Pipeline va da luong
ASYNC_CAMERA_ENABLE    = True   # Luong capture rieng khong lag camera RTSP/Webcam
ASYNC_WORKER_ENABLE    = True   # Worker background cho AI / QR
FACE_SKIP_FRAMES       = 1      # Voi YuNet/SFace co the chay moi 1-2 frame
FACE_SCALE             = 1.0    # YuNet chay truc tiep 1.0 hoac 0.5 tuy do phan giai
FRAME_MAX_WIDTH        = int(os.environ.get("STEM_FRAME_MAX_WIDTH", "1920"))  # [RTX 2050 + xa-cong] 1920px (Full HD) giup mat HS o xa to gap 1.5x (RTX 2050 xu ly SFace ~3-4ms)
GPU_DEVICE_ID          = int(os.environ.get("STEM_GPU_DEVICE_ID", "1"))       # [RTX 2050] DirectML adapter: 1 = GPU roi NVIDIA (laptop 2 GPU), tu fallback 0 neu may chi co 1 GPU
SKIP_RECOG_FOR_DONE_TRACKS = True   # [crowd-20] Bo qua SFace & Liveness cho track da diem danh xong -> giai phong CPU cho HS phia sau
SKIP_RECOG_IOU_THRESHOLD   = 0.45   # Nguong IoU de khop mat YuNet voi track da diem danh xong

# [Storage & Retention Policy]
VIOLATION_RETENTION_DAYS       = 30  # Tu dong don dep anh vi pham cu hon 30 ngay tren Edge
OFFLINE_PROOFS_RETENTION_DAYS  = 7   # Tu dong don dep anh tam offline cu hon 7 ngay

# [v1-mod Legacy Fallback] Haar Cascade
HAAR_SCALE_FACTOR  = 1.05
HAAR_MIN_NEIGHBORS = 4
HAAR_MIN_SIZE      = (40, 40)   # pixel

# ── [v4] Kiem tra trang phuc (uniform_checker.py) -----------------------------
UNIFORM_CHECK_ENABLE   = True   # Bat/tat kiem tra trang phuc tich hop
UNIFORM_CHECK_INTERVAL = 6      # Chi chay HOG+AI moi 6 frame (~0.2s - 0.3s) giup bat loi tuc thi
UNIFORM_VIOLATION_COOLDOWN = 35 # Giay — da toi uu tu 90s tranh bo sot vi pham ke tiep

# ── Mau sac (BGR) ------------------------------------------------------------
COLOR_SUCCESS       = (0, 220, 80)
COLOR_ERROR         = (0, 0, 220)
COLOR_INFO          = (220, 180, 0)
COLOR_VIOLATION     = (0, 80, 255)
COLOR_FACE_OK       = (50, 220, 50)     # Xanh la  - co the + da quet QR
COLOR_FACE_WARN     = (0, 200, 255)     # Vang cam - biet nhung chua quet
COLOR_FACE_STRANGER = (30, 30, 220)     # Do       - nguoi la
COLOR_FACE_SCAN     = (180, 180, 180)   # Xam      - dang quet Haar nhanh

# [v2] HUD tren camera
SHOW_CLOCK      = True
SHOW_STATS      = True
BANNER_DURATION = 3.0

# ── [v6] Multi-Object Tracking (MOT) & Spatial Fusion -------------------------
# Cho phep nhan dien CUNG LUC nhieu nguoi (3-8) ma khong nham lan du lieu
# QR / khuon mat / trang phuc giua tung nguoi. Xem chi tiet: tracker.py
MOT_ENABLE             = True   # Bat/tat Multi-Object Tracker
MOT_DETECT_INTERVAL    = 15     # [fps-stable] Chay HOG PersonDetector moi 15 frame (giam ~50% CPU tranh chap voi Face AI)
MOT_MAX_TRACKS         = 25     # [crowd-20] Theo doi toi da 25 nguoi cung luc (du du phong cho 20 HS + nguoi di kem/track tam)
MOT_MAX_DISAPPEARED    = 45     # So frame toi da 1 track duoc giu khi mat dau
MOT_IOU_THRESHOLD      = 0.25   # Nguong IoU de khop track (uu tien)
MOT_MAX_CENTROID_DIST  = 140.0  # px — nguong fallback khop theo centroid
MOT_DRAW_TRACKS        = True   # Mac dinh bat ve khung quet dong thoi Khuon mat & Body (Trang phuc)
MOT_ATTENDANCE_COOLDOWN = 10    # Giay — tranh commit diem danh lap cho cung track

# ── Nhan dien Trang phuc 54 Dan toc (Hybrid TFLite + Gemini Vision) -----------
ETHNIC_54_VISION_ENABLE = True   # Bat AI Hybrid (Gemini Vision) nhan dien 54 dan toc VN chay ngam
ETHNIC_54_AUTO_COLLECT  = True   # Tu dong luu anh da xac nhan vao uniform_dataset_54/train/<dan_toc>/
ETHNIC_54_CACHE_TTL_S   = 600    # Giay — moi hoc sinh chi goi Gemini Vision toi da 1 lan trong 10 phut

# ── MJPEG Preview Stream Server ----------------------------------------------
# Bat/tat tinh nang stream giao dien da xu ly ve thiet bi camera
STREAM_ENABLE   = True
STREAM_PORT     = 8081      # Cong HTTP stream mac dinh cho Camera 1 (8081)
STREAM_QUALITY  = 45        # Chat luong JPEG (0-100); 45 la toi uu sieu toc cho mang Cloudflare Tunnel ma van rat net
STREAM_FPS      = 15        # [fps-stable] 15 FPS cho MJPEG preview (giam 50% tai nen JPEG, van muot tren Web)


import configparser

# ── Cấu hình kết nối Máy Chủ Trường Học (Laptop / Raspberry Pi) ─────────────
# Đọc từ file cấu hình /etc/stem_camera.conf hoặc biến môi trường (H-4, C-3)
# Bảo mật: Tuyệt đối KHÔNG hardcode secret_key trong source code!
_local_conf = os.path.join(BASE_DIR, "data", "camera.conf")
_alt_local_conf = os.path.join(BASE_DIR, "camera.conf")
_env_conf = os.environ.get("STEM_CAMERA_CONF", "")

if _env_conf and os.path.isfile(_env_conf):
    _conf_file = _env_conf
elif os.path.isfile(_local_conf):
    _conf_file = _local_conf
elif os.path.isfile(_alt_local_conf):
    _conf_file = _alt_local_conf
else:
    _conf_file = "/etc/stem_camera.conf"

_pi_cfg = configparser.ConfigParser(interpolation=None)  # mat khau RTSP co the chua %40
if os.path.isfile(_conf_file):
    try:
        _pi_cfg.read(_conf_file, encoding="utf-8")
    except Exception as _e:
        print(f"[CONFIG] Không thể đọc file cấu hình {_conf_file}: {_e}")

_cam_sec = _pi_cfg["camera"] if "camera" in _pi_cfg else {}

# Tự động nạp cấu hình mới nhất từ database địa phương nếu có
_db_stem_path = os.path.join(BASE_DIR, "..", "backend", "data", "stem_platform.db")
if os.path.isfile(_db_stem_path):
    try:
        import sqlite3
        _c_stem = sqlite3.connect(_db_stem_path)
        _r_stem = _c_stem.execute(
            "SELECT id, school_id, name, location, stream_type, stream_url, secret_key, uniform_check "
            "FROM camera_stations WHERE (status != 'DISABLED' OR status IS NULL) "
            "ORDER BY id DESC LIMIT 1"
        ).fetchone()
        _c_stem.close()
        if _r_stem:
            _cam_sec["camera_id"] = str(_r_stem[0])
            _cam_sec["school_id"] = str(_r_stem[1])
            if _r_stem[2]: _cam_sec["camera_name"] = str(_r_stem[2])
            if _r_stem[3]: _cam_sec["location"] = str(_r_stem[3])
            if _r_stem[4]: _cam_sec["stream_type"] = str(_r_stem[4])
            if _r_stem[5]: _cam_sec["stream_url"] = str(_r_stem[5])
            if _r_stem[6]: _cam_sec["secret_key"] = str(_r_stem[6])
            if _r_stem[7] is not None: _cam_sec["uniform_check"] = "true" if _r_stem[7] else "false"
    except Exception:
        pass

def _clean_val(v, default=""):
    val = v if v is not None else default
    val = str(val).strip()
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        val = val[1:-1].strip()
    return val

SCHOOL_ID       = int(_clean_val(os.environ.get("STEM_SCHOOL_ID", _cam_sec.get("school_id", "9")), "9"))
CAMERA_ID       = int(_clean_val(os.environ.get("STEM_CAMERA_ID", _cam_sec.get("camera_id", "1019")), "1019"))
CAMERA_NAME     = _clean_val(os.environ.get("STEM_CAMERA_NAME", _cam_sec.get("camera_name", "Camera 1")), "Camera 1")
CAMERA_LOCATION = _clean_val(os.environ.get("STEM_CAMERA_LOCATION", _cam_sec.get("location", "Cổng 1")), "Cổng 1")
STREAM_TYPE     = _clean_val(os.environ.get("STEM_STREAM_TYPE", _cam_sec.get("stream_type", "WEBCAM")), "WEBCAM")
_raw_stream_url = _clean_val(os.environ.get("STEM_STREAM_URL", _cam_sec.get("stream_url", "0")), "0")
CAMERA_INDEX    = int(_raw_stream_url) if _raw_stream_url.isdigit() else _raw_stream_url
CAMERA_SECRET   = _clean_val(os.environ.get("STEM_CAMERA_SECRET", _cam_sec.get("secret_key", "FAvv-yv5qZH8WXkoqSSGy5-GwrMyYW-J")))
SERVER_API_URL  = _clean_val(os.environ.get("STEM_SERVER_URL", _cam_sec.get("server_url", "http://localhost:8000")), "http://localhost:8000").rstrip("/")

_env_uniform = os.environ.get("STEM_UNIFORM_CHECK")
if _env_uniform is not None:
    UNIFORM_CHECK_ENABLE = _clean_val(_env_uniform).lower() in ("true", "1", "yes")
elif "uniform_check" in _cam_sec:
    UNIFORM_CHECK_ENABLE = _clean_val(_cam_sec.get("uniform_check", "true")).lower() in ("true", "1", "yes")

if not CAMERA_SECRET:
    print("[CẢNH BÁO BẢO MẬT] Chưa cấu hình CAMERA_SECRET cho trạm camera này.")
    print("                   Hãy tạo file /etc/stem_camera.conf hoặc đặt biến môi trường STEM_CAMERA_SECRET.")



# Gio bat dau buoi chieu cho quy dinh trang phuc (chieu Thu 2: ao co do sao vang)
UNIFORM_AFTERNOON_START_HOUR = 12

# Tu gio nay tro di la buoi toi: ao tu do, chi yeu cau quan dai (Thu 2..Thu 6)
UNIFORM_EVENING_START_HOUR = 18

# ---- CHONG GIA MAO (anh in / anh the / man hinh) - MiniFASNet, quyet dinh theo trung binh nhieu khung ----
LIVE_WINDOW       = 8     # So khung gan nhat dung de tinh diem "mat that" trung binh
LIVE_MIN_FRAMES   = 4     # Can it nhat 4 khung de xac nhan MAT THAT -> moi duoc diem danh
LIVE_PASS_MEAN    = 0.35  # Diem mat that TB >= 0.35 -> MAT THAT (that: trung vi 0.93; HS that tren camera nay co luc chi 0.46-0.49)
SPOOF_MIN_FRAMES  = 6     # Can it nhat 6 khung de ket luan GIA MAO (bao dong)
SPOOF_MAX_MEAN    = 0.25  # Diem mat that TB <= 0.25 va >= 70% khung < 0.30 -> GIA MAO (anh in gia lap: trung vi 0.00)
LIVE_MIN_FACE_PX  = 36    # [xa-cong] Dong bo voi RECOG_MIN_FACE_PX=36 de khong chan HS o xa tai buoc Liveness
REQUIRE_LIVENESS_FOR_ATTENDANCE = True  # Chi diem danh khi da xac nhan MAT THAT
PAPER_BLOCK_RATIO = 0.50  # >= 50% khung thay mep giay/vien the o >= 2 phia quanh mat -> KHONG diem danh
PAPER_SPOOF_RATIO = 0.60  # >= 60% khung thay mep giay + diem mat that TB < 0.6 -> bao GIA MAO
IR_SAT_MAX        = 16.0  # Do bao hoa mau TB < 16 -> camera dang che do dem (hong ngoai, anh den trang)
LIVE_PASS_MEAN_IR = 0.30  # Ban dem: nguong xac nhan mat that thap hon (mo hinh hoc tren anh mau)
SPOOF_MAX_MEAN_IR = 0.10  # Ban dem: chi bao gia mao theo mo hinh khi rat chac (TB <= 0.10 va >= 85% khung thap)
