# =====================================================================
#  CAI DAT TREN MAY CHINH - chay 1 lan bang PowerShell (Run as Administrator):
#    powershell -ExecutionPolicy Bypass -File .\failover\install_primary.ps1
# =====================================================================
. "$PSScriptRoot\config.ps1"
. "$PSScriptRoot\common.ps1"
. "$PSScriptRoot\tasks.ps1"
Assert-Admin

Write-Host "== Cai dat MAY CHINH ($env:COMPUTERNAME) ==" -ForegroundColor Cyan
if (-not (Get-Service cloudflared -ErrorAction SilentlyContinue)) {
    Write-Host "Chua co dich vu cloudflared tren may nay." -ForegroundColor Red; exit 1
}

# 1. Thu muc chia se cho may du phong
New-Item -ItemType Directory -Force -Path $SnapshotDir | Out-Null
if (-not (Get-SmbShare -Name $ShareName -ErrorAction SilentlyContinue)) {
    New-SmbShare -Name $ShareName -Path $SnapshotDir -ChangeAccess "Everyone" | Out-Null
}
# Bat "File and Printer Sharing" (ten nhom khong phu thuoc ngon ngu Windows)
Enable-NetFirewallRule -Group "@FirewallAPI.dll,-28502" -ErrorAction SilentlyContinue
Write-Host "  + Chia se $SnapshotDir thanh \\$PrimaryHost\$ShareName" -ForegroundColor Green
Open-Port8000

# 2. Chup du lieu lan dau
Write-Host "  ... chup du lieu lan dau"
& "$PSScriptRoot\primary_snapshot.ps1"
if ($LASTEXITCODE -ne 0) { Write-Host "Chup du lieu that bai - xem logs\failover.log" -ForegroundColor Red; exit 1 }

# 3. Task tu dong
Register-RepeatTask "EduSAMS Primary Snapshot" "$PSScriptRoot\primary_snapshot.ps1" $SnapshotIntervalMinutes
# cloudflared chuyen sang Manual: primary_guard se bat no khi chac chan may du phong khong ACTIVE
Set-Service cloudflared -StartupType Manual
Register-LoopTask "EduSAMS Primary Guard" "$PSScriptRoot\primary_guard.ps1"

Write-Host ""
Write-Host "XONG. Kiem tra log: $LogFile" -ForegroundColor Cyan
Write-Host "Luu y: tren may du phong can dang nhap thu muc chia se bang tai khoan cua MAY NAY ($env:COMPUTERNAME\$env:USERNAME)."
