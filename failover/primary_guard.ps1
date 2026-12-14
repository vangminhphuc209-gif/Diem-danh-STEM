# =====================================================================
#  CHAY TREN MAY CHINH (chay nen lien tuc tu luc khoi dong, quyen SYSTEM)
#  Quyet dinh may chinh co duoc bat cloudflared hay khong, de khong bao gio
#  co 2 may cung nhan request (du lieu se bi tach lam doi):
#   - May du phong dang ACTIVE (backend may du phong dang chay) -> TAT cloudflared may chinh.
#   - Dang cho primary_restore.ps1 (co thu muc return\)        -> giu cloudflared TAT.
#   - Con lai                                                  -> BAT cloudflared.
#  Muon tu tay quan ly cloudflared: tao file .run\failover\primary_hold
# =====================================================================
. "$PSScriptRoot\config.ps1"
. "$PSScriptRoot\common.ps1"

$lastAlert = [datetime]::MinValue
Write-Log "Primary guard khoi dong. Theo doi may du phong: $StandbyHealthUrl"

while ($true) {
    $svc = Get-Service cloudflared -ErrorAction SilentlyContinue
    $returnPending = Test-Path (Join-Path $SnapshotDir "$ReturnDirName\manifest.json")

    if ($svc -and -not (Test-Path $HoldFile)) {
        $standbyActive = Test-Health $StandbyHealthUrl
        if ($standbyActive -or $returnPending) {
            if ($svc.Status -eq "Running") {
                Stop-Service cloudflared -ErrorAction SilentlyContinue
                Write-Log "Da tat cloudflared may chinh (may du phong ACTIVE hoac dang cho tra du lieu)." "WARN"
            }
            if (((Get-Date) - $lastAlert).TotalMinutes -ge 10) {
                if ($returnPending) {
                    Send-Alert "May du phong da tra du lieu. Chay failover\primary_restore.ps1 (quyen Admin) tren may chinh de phuc vu tro lai."
                } else {
                    Send-Alert "May du phong dang phuc vu edusams.pro.vn. Khi san sang tra ve may chinh: chay failover\failback.ps1 tren may du phong."
                }
                $lastAlert = Get-Date
            }
        }
        elseif ($svc.Status -ne "Running") {
            try {
                Start-Service cloudflared -ErrorAction Stop
                Write-Log "Da bat cloudflared may chinh."
            } catch { Write-Log "Khong bat duoc cloudflared: $($_.Exception.Message)" "ERROR" }
        }
    }
    Start-Sleep -Seconds 20
}
