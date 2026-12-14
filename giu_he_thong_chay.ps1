# giu_he_thong_chay.ps1 — Tu bat lai Web (cong 8000) va Tram camera neu bi tat.
# Duoc Task Scheduler goi moi 5 phut va moi khi dang nhap Windows (tac vu "EduSAMS - Giu he thong chay").
# Chi BAT nhung gi dang tat; khong dong/khoi dong lai thu dang chay.

$ErrorActionPreference = 'SilentlyContinue'
$Root   = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $Root 'backend\venv\Scripts\python.exe'
$LogDir = Join-Path $Root 'backend\logs'
New-Item -ItemType Directory -Force $LogDir | Out-Null
$Log    = Join-Path $LogDir 'giu_he_thong_chay.log'

function Write-Log($msg) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $msg" | Add-Content -Path $Log -Encoding utf8
}

# Chong chay chong: neu lan truoc chua xong thi bo qua
$mutex = New-Object System.Threading.Mutex($false, 'Global\EduSAMS_GiuHeThong')
if (-not $mutex.WaitOne(0)) { exit 0 }

try {
    # 1) Web (FastAPI cong 8000)
    $webUp = [bool](Get-NetTCPConnection -LocalPort 8000 -State Listen)
    if (-not $webUp) {
        Write-Log 'Web (cong 8000) dang TAT -> bat lai'
        Start-Process cmd.exe -WindowStyle Minimized -ArgumentList @(
            '/k', "chcp 65001 >nul && title STEM Backend && cd /d `"$Root\backend`" && `"$Python`" run.py")
    }

    # 2) Tram camera (supervisor.py)
    $procs = Get-CimInstance Win32_Process -Filter "Name like 'python%'"
    $camUp = [bool]($procs | Where-Object { $_.CommandLine -match 'supervisor\.py' })
    if (-not $camUp) {
        if (-not $webUp) { Start-Sleep -Seconds 20 }   # cho web len truoc de tram lay cau hinh camera
        Write-Log 'Tram camera (supervisor.py) dang TAT -> bat lai'
        Start-Process cmd.exe -WindowStyle Minimized -ArgumentList @(
            '/k', "chcp 65001 >nul && title STEM Camera AI && cd /d `"$Root`" && call run_camera.bat")
    }

    # 3) Duong ham Cloudflare (dich vu Windows, thuong tu chay)
    $cf = Get-Service cloudflared
    if ($cf -and $cf.Status -ne 'Running') {
        Write-Log "Duong ham Cloudflare dang $($cf.Status) -> thu bat lai"
        Start-Service cloudflared
    }
}
finally {
    $mutex.ReleaseMutex()
}
