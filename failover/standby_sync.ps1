# =====================================================================
#  CHAY TREN MAY DU PHONG (Task Scheduler goi moi vai phut)
#  Keo ban chup moi nhat tu may chinh ve thu muc du an cua may nay.
#  KHONG chay khi may du phong dang ACTIVE (luc do du lieu tren may nay la ban that).
# =====================================================================
. "$PSScriptRoot\config.ps1"
. "$PSScriptRoot\common.ps1"

if ((Get-FailoverState) -eq "ACTIVE") {
    Write-Log "Dang ACTIVE - bo qua dong bo de khong ghi de du lieu that." "WARN"
    exit 0
}

$manifestPath = Join-Path $SharePath "manifest.json"
if (-not (Test-Path $manifestPath)) {
    Write-Log "Khong doc duoc $manifestPath (may chinh tat, chua chia se thu muc, hoac sai quyen)." "WARN"
    exit 1
}

$manifest  = Get-Content $manifestPath -Raw | ConvertFrom-Json
$createdAt = [datetime]::Parse($manifest.created_at)
$lastFile  = Join-Path $StateDir "last_sync.txt"
$last      = if (Test-Path $lastFile) { [datetime]::Parse((Get-Content $lastFile -Raw).Trim()) } else { [datetime]::MinValue }

$ageMin = ((Get-Date) - $createdAt).TotalMinutes
if ($ageMin -gt $MaxSnapshotAgeMinutes) {
    Write-Log ("Ban chup tren may chinh da cu {0:N0} phut - kiem tra task chup du lieu tren may chinh." -f $ageMin) "WARN"
}
if ($createdAt -le $last) { exit 0 }   # khong co gi moi

if (Import-Snapshot $SharePath) {
    Set-Content -Path $lastFile -Value $manifest.created_at -Encoding ASCII
    Write-Log ("Da dong bo ban chup luc {0:HH:mm:ss dd/MM}." -f $createdAt)
    exit 0
}
Write-Log "Dong bo chua xong (xem loi o tren). Neu backend dang chay tren may du phong, hay tat no: khi PASSIVE may nay khong duoc chay backend." "WARN"
exit 1
