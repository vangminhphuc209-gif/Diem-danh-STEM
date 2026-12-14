# =====================================================================
#  CHAY TREN MAY CHINH (Task Scheduler goi moi vai phut)
#  Chup ban sao nhat quan cua database + thu muc upload vao $SnapshotDir,
#  thu muc nay duoc chia se cho may du phong doc qua LAN.
# =====================================================================
. "$PSScriptRoot\config.ps1"
. "$PSScriptRoot\common.ps1"

if (Test-Path (Join-Path $SnapshotDir "$ReturnDirName\manifest.json")) {
    Write-Log "Dang cho primary_restore.ps1 (co du lieu tra ve tu may du phong) - tam dung chup." "WARN"
    exit 0
}
exit ([int](-not (Export-Snapshot $SnapshotDir)))
