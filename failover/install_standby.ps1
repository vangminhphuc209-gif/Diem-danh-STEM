# =====================================================================
#  CAI DAT TREN MAY DU PHONG - chay 1 lan bang PowerShell (Run as Administrator):
#    powershell -ExecutionPolicy Bypass -File .\failover\install_standby.ps1
#  Truoc do can:
#   - Da cai cloudflared bang lenh "Add a replica" lay tu Cloudflare (cung tunnel edusams.pro.vn)
#   - Da luu mat khau mang toi may chinh:  cmdkey /add:<IP may chinh> /user:<TEN-MAY-CHINH>\<user> /pass
# =====================================================================
. "$PSScriptRoot\config.ps1"
. "$PSScriptRoot\common.ps1"
. "$PSScriptRoot\tasks.ps1"
Assert-Admin

Write-Host "== Cai dat MAY DU PHONG ($env:COMPUTERNAME) ==" -ForegroundColor Cyan
if (-not (Get-Service cloudflared -ErrorAction SilentlyContinue)) {
    Write-Host "Chua co dich vu cloudflared. Vao Cloudflare > Tunnels > edusams.pro.vn > Add a replica, chay lenh cai dat roi chay lai script nay." -ForegroundColor Red
    exit 1
}

# 1. May du phong o che do cho: cloudflared tat, backend tat
Set-Service cloudflared -StartupType Manual
Stop-Service cloudflared -ErrorAction SilentlyContinue
Stop-LocalBackend
if (-not (Test-Path $StateFile)) { Set-FailoverState "PASSIVE" }
Write-Host "  + cloudflared: Manual + da tat. Trang thai: $(Get-FailoverState)" -ForegroundColor Green
Open-Port8000

# 2. Kiem tra ket noi toi may chinh
if (-not (Test-Path (Join-Path $SharePath "manifest.json"))) {
    Write-Host "Khong doc duoc $SharePath\manifest.json." -ForegroundColor Red
    Write-Host "Kiem tra: may chinh da chay install_primary.ps1, cung mang LAN, va da luu mat khau bang cmdkey." -ForegroundColor Red
    exit 1
}
if (-not (Test-Health $PrimaryHealthUrl)) {
    Write-Host "Canh bao: khong goi duoc $PrimaryHealthUrl - kiem tra firewall cong 8000 tren may chinh." -ForegroundColor Yellow
}

# 3. Dong bo lan dau
Write-Host "  ... dong bo du lieu lan dau"
& "$PSScriptRoot\standby_sync.ps1"
if ($LASTEXITCODE -ne 0) { Write-Host "Dong bo that bai - xem $LogFile" -ForegroundColor Red; exit 1 }

# 4. Task tu dong
Register-RepeatTask "EduSAMS Standby Sync" "$PSScriptRoot\standby_sync.ps1" $SyncIntervalMinutes -AsCurrentUser
Register-LoopTask   "EduSAMS Standby Watchdog" "$PSScriptRoot\standby_watchdog.ps1"

Write-Host ""
Write-Host "XONG. Log: $LogFile" -ForegroundColor Cyan
Write-Host "Luu y: KHONG chay start.bat tren may nay khi dang PASSIVE (may chinh se tuong may du phong dang tiep quan)." -ForegroundColor Yellow
Write-Host "Task dong bo chi chay khi da dang nhap Windows - nen bat tu dong dang nhap cho may du phong." -ForegroundColor Yellow
