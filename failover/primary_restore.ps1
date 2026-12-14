# =====================================================================
#  CHAY BANG TAY TREN MAY CHINH (quyen Administrator) sau failback.ps1.
#  Buoc 2/2: nhan du lieu moi nhat tu may du phong, roi phuc vu tro lai.
#   - Tat cloudflared + backend may chinh
#   - Sao luu database hien tai cua may chinh vao backend\data\backups\pre_failback_*
#   - Thay bang du lieu tu thu muc return\, bat lai backend + cloudflared
# =====================================================================
. "$PSScriptRoot\config.ps1"
. "$PSScriptRoot\common.ps1"

$returnDir = Join-Path $SnapshotDir $ReturnDirName
if (-not (Test-Path (Join-Path $returnDir "manifest.json"))) {
    Write-Host "Khong co du lieu tra ve trong $returnDir. Hay chay failback.ps1 tren may du phong truoc." -ForegroundColor Yellow
    exit 1
}
if (Test-Health $StandbyHealthUrl) {
    Write-Host "Backend may du phong van dang chay - chay failback.ps1 tren may du phong truoc." -ForegroundColor Red
    exit 1
}

Stop-Service cloudflared -ErrorAction SilentlyContinue
Stop-LocalBackend
Start-Sleep -Seconds 3

# Giu lai ban cu cua may chinh phong khi can doi chieu
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$keep  = Join-Path $ProjectRoot "backend\data\backups\pre_failback_$stamp"
New-Item -ItemType Directory -Force -Path $keep | Out-Null
foreach ($rel in $Databases) {
    $src = Join-Path $ProjectRoot $rel
    if (Test-Path $src) {
        & $Python "$PSScriptRoot\snapshot_db.py" snapshot $src (Join-Path $keep (Split-Path $rel -Leaf)) 2>&1 | Out-Null
    }
}
Write-Log "Da sao luu database cu cua may chinh vao $keep"

if (-not (Import-Snapshot $returnDir)) {
    Write-Host "Nhap du lieu that bai. Du lieu cu van con o $keep. Web dang tat - xem logs\failover.log." -ForegroundColor Red
    exit 1
}

# Chuyen thu muc return di cho khac (khong xoa) de primary_guard cho phep bat cloudflared
Move-Item $returnDir (Join-Path $SnapshotDir "return_done_$stamp") -Force

if (-not (Start-LocalBackend)) {
    Write-Host "Backend khong khoi dong duoc. Chay start.bat de xem loi." -ForegroundColor Red
    exit 1
}
Start-Service cloudflared -ErrorAction SilentlyContinue
Export-Snapshot $SnapshotDir | Out-Null   # ban chup moi cho may du phong ngay
Write-Log "Failback hoan tat - may chinh phuc vu tro lai."
Write-Host "XONG. May chinh da phuc vu edusams.pro.vn tro lai." -ForegroundColor Green
