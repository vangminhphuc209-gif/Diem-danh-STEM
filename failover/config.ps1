# =====================================================================
#  EduSAMS failover - CAU HINH CHUNG (dung cho ca may chinh va may du phong)
#  Sua cac gia tri duoi day cho phu hop, roi copy nguyen thu muc failover\
#  sang may du phong (thu muc du an tren may du phong cung co failover\).
# =====================================================================

# Thu muc goc du an (tu dong = thu muc cha cua failover\)
$ProjectRoot = Split-Path -Parent $PSScriptRoot

# ---------- MAY CHINH ----------
# IP LAN cua may chinh (may du phong dung IP nay de kiem tra va lay du lieu)
$PrimaryHost = "192.168.1.71"

# Thu muc tren MAY CHINH chua ban chup du lieu, duoc chia se qua mang LAN
$SnapshotDir = "C:\EduSAMS-Sync"
$ShareName   = "edusams-sync"

# ---------- MAY DU PHONG ----------
# IP LAN cua may du phong (may chinh dung IP nay de biet may du phong co dang ACTIVE khong)
$StandbyHost = "192.168.1.2"
$StandbyHealthUrl = "http://${StandbyHost}:8000/health/live"

# Duong dan mang toi thu muc chia se cua may chinh
$SharePath = "\\$PrimaryHost\$ShareName"

# URL kiem tra may chinh con song hay khong (backend FastAPI)
$PrimaryHealthUrl = "http://${PrimaryHost}:8000/health/live"

# URL kiem tra backend tren chinh may du phong
$LocalHealthUrl = "http://127.0.0.1:8000/health/live"

# ---------- DU LIEU CAN DONG BO ----------
# Cac file SQLite (duong dan tuong doi so voi $ProjectRoot)
$Databases = @(
    "backend\data\stem_platform.db"
)
# Cac thu muc file (anh tai len...) can dong bo them
$Folders = @(
    "backend\uploads"
)

# ---------- THONG SO ----------
$SnapshotIntervalMinutes = 5    # may chinh chup du lieu moi X phut
$SyncIntervalMinutes     = 5    # may du phong keo du lieu moi X phut
$CheckIntervalSeconds    = 30   # watchdog kiem tra may chinh moi X giay
$FailThreshold           = 3    # so lan loi lien tiep truoc khi chuyen sang du phong
$MaxSnapshotAgeMinutes   = 30   # canh bao neu ban chup cu hon X phut

# ---------- THONG BAO (tuy chon) ----------
# Dien token bot Telegram + chat id de nhan canh bao qua Telegram. De trong = chi popup + log.
$TelegramBotToken = ""
$TelegramChatId   = ""

# ---------- NOI BO (khong can sua) ----------
$StateDir  = Join-Path $ProjectRoot ".run\failover"
$StateFile = Join-Path $StateDir "state.txt"     # PASSIVE | ACTIVE
$LogFile   = Join-Path $ProjectRoot "logs\failover.log"
$HoldFile  = Join-Path $StateDir "primary_hold"  # co file nay -> primary_guard khong dong vao cloudflared
$ReturnDirName = "return"                        # thu muc con trong $SnapshotDir chua du lieu tra ve khi failback
$Python    = Join-Path $ProjectRoot "backend\venv\Scripts\python.exe"
if (-not (Test-Path $Python)) { $Python = "python" }
