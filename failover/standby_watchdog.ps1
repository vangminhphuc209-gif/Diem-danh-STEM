# =====================================================================
#  CHAY TREN MAY DU PHONG (chay nen lien tuc, Task Scheduler bat khi dang nhap)
#  - PASSIVE: theo doi may chinh. May chinh khong tra loi $FailThreshold lan lien tiep
#             -> bat backend + dich vu cloudflared tren may nay -> ACTIVE.
#  - ACTIVE : giu backend + cloudflared chay. Neu may chinh song lai thi CHI canh bao,
#             viec chuyen ve (failback) lam bang tay voi failback.ps1 de khong mat du lieu.
#  Can quyen Administrator (de bat/tat dich vu cloudflared).
# =====================================================================
. "$PSScriptRoot\config.ps1"
. "$PSScriptRoot\common.ps1"

$fails = 0
$lastBackAlert = [datetime]::MinValue
Write-Log "Watchdog khoi dong. Trang thai: $(Get-FailoverState). Theo doi $PrimaryHealthUrl"

function Invoke-Failover {
    Write-Log "May chinh mat lien lac $FailThreshold lan lien tiep - bat dau chuyen sang may du phong." "WARN"
    if (-not (Test-Internet)) {
        Write-Log "Chinh may du phong cung mat Internet - KHONG chuyen (co the loi mang o day)." "WARN"
        return
    }
    if (-not (Start-LocalBackend)) {
        Send-Alert "May chinh hong nhung backend may du phong KHONG khoi dong duoc. Can xu ly gap!"
        return
    }
    try {
        Start-Service cloudflared -ErrorAction Stop
    } catch {
        Send-Alert "Khong bat duoc dich vu cloudflared tren may du phong: $($_.Exception.Message)"
        return
    }
    Set-FailoverState "ACTIVE"
    $lastFile = Join-Path $StateDir "last_sync.txt"
    $last = if (Test-Path $lastFile) { (Get-Content $lastFile -Raw).Trim() } else { "chua tung dong bo" }
    Send-Alert "MAY CHINH KHONG TRA LOI - may du phong $env:COMPUTERNAME da tiep quan edusams.pro.vn. Du lieu tinh den ban chup: $last"
}

while ($true) {
    $state = Get-FailoverState

    if ($state -eq "ACTIVE") {
        # Giu cho may du phong phuc vu on dinh (vd sau khi khoi dong lai may)
        if (-not (Test-Health $LocalHealthUrl)) { Start-LocalBackend | Out-Null }
        if ((Get-Service cloudflared -ErrorAction SilentlyContinue).Status -ne "Running") {
            try { Start-Service cloudflared -ErrorAction Stop } catch { Write-Log "Khong bat duoc cloudflared: $($_.Exception.Message)" "ERROR" }
        }
        if ((Test-Health $PrimaryHealthUrl) -and ((Get-Date) - $lastBackAlert).TotalMinutes -ge 10) {
            Send-Alert "May chinh da song lai. Khi tien, chay failover\failback.ps1 tren may du phong de tra lai cho may chinh (dung cloudflared + backend tren may chinh truoc)."
            $lastBackAlert = Get-Date
        }
    }
    else {
        if (Test-Health $PrimaryHealthUrl) {
            if ($fails -gt 0) { Write-Log "May chinh tra loi tro lai sau $fails lan loi." }
            $fails = 0
            # PASSIVE ma cloudflared van chay -> 2 may cung nhan request -> du lieu bi tach. Tat di.
            if ((Get-Service cloudflared -ErrorAction SilentlyContinue).Status -eq "Running") {
                Stop-Service cloudflared -ErrorAction SilentlyContinue
                Write-Log "Da tat cloudflared tren may du phong (dang PASSIVE, may chinh van song)." "WARN"
            }
        }
        else {
            $fails++
            Write-Log "May chinh khong tra loi ($fails/$FailThreshold)." "WARN"
            if ($fails -ge $FailThreshold) {
                Invoke-Failover
                $fails = 0
            }
        }
    }
    Start-Sleep -Seconds $CheckIntervalSeconds
}
