# =====================================================================
#  CHAY BANG TAY TREN MAY DU PHONG (quyen Administrator) khi may chinh da song lai.
#  Buoc 1/2 cua viec tra ve may chinh:
#   - Tat cloudflared + backend may du phong (web tam ngung vai phut)
#   - Chup du lieu MOI NHAT cua may du phong gui vao may chinh (\\may-chinh\edusams-sync\return)
#   - Dat lai trang thai PASSIVE
#  Sau do chay failover\primary_restore.ps1 tren may chinh (buoc 2/2).
# =====================================================================
. "$PSScriptRoot\config.ps1"
. "$PSScriptRoot\common.ps1"

if ((Get-FailoverState) -ne "ACTIVE") {
    Write-Host "May nay dang PASSIVE, khong co gi de tra ve." -ForegroundColor Yellow
    exit 0
}
if (-not (Test-Path $SharePath)) {
    Write-Host "Khong truy cap duoc $SharePath. Kiem tra may chinh da bat va thu muc chia se." -ForegroundColor Red
    exit 1
}
$answer = Read-Host "Web se tam ngung trong luc chuyen. Tiep tuc tra ve may chinh? (y/N)"
if ($answer -notin @("y", "Y")) { exit 0 }

# Dung watchdog de no khong tu bat lai cloudflared/backend trong luc chuyen
Stop-ScheduledTask -TaskName "EduSAMS Standby Watchdog" -ErrorAction SilentlyContinue

Stop-Service cloudflared -ErrorAction SilentlyContinue
Stop-LocalBackend
Start-Sleep -Seconds 3

$returnDir = Join-Path $SharePath $ReturnDirName
Remove-Item $returnDir -Recurse -Force -ErrorAction SilentlyContinue
if (-not (Export-Snapshot $returnDir)) {
    Write-Host "Chup du lieu that bai - bat lai may du phong de web khong bi gian doan." -ForegroundColor Red
    Start-LocalBackend | Out-Null
    Start-Service cloudflared -ErrorAction SilentlyContinue
    Start-ScheduledTask -TaskName "EduSAMS Standby Watchdog" -ErrorAction SilentlyContinue
    exit 1
}

Set-FailoverState "PASSIVE"
# Danh dau da dong bo toi bay gio: khong keo lai ban chup CU cua may chinh de len du lieu moi
Set-Content -Path (Join-Path $StateDir "last_sync.txt") -Value (Get-Date).ToString("o") -Encoding ASCII
Start-ScheduledTask -TaskName "EduSAMS Standby Watchdog" -ErrorAction SilentlyContinue

Write-Log "Failback buoc 1 xong: du lieu da gui vao $returnDir"
Write-Host ""
Write-Host "XONG BUOC 1. Bay gio tren MAY CHINH, mo PowerShell (Run as Administrator) va chay:" -ForegroundColor Green
Write-Host "    powershell -ExecutionPolicy Bypass -File <thu muc du an>\failover\primary_restore.ps1" -ForegroundColor Green
