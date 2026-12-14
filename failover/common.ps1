# Ham dung chung cho cac script failover. Duoc dot-source sau config.ps1.

New-Item -ItemType Directory -Force -Path $StateDir, (Split-Path $LogFile) | Out-Null

function Write-Log([string]$Message, [string]$Level = "INFO") {
    $line = "{0} [{1}] {2}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Level, $Message
    Write-Host $line
    try { Add-Content -Path $LogFile -Value $line -Encoding UTF8 } catch {}
}

function Send-Alert([string]$Message) {
    Write-Log $Message "ALERT"
    # Popup tren man hinh may nay (khong chan script)
    try { Start-Process -FilePath "msg.exe" -ArgumentList "*", "/TIME:0", "[EduSAMS] $Message" -WindowStyle Hidden } catch {}
    if ($TelegramBotToken -and $TelegramChatId) {
        try {
            $body = @{ chat_id = $TelegramChatId; text = "[EduSAMS $env:COMPUTERNAME] $Message" }
            Invoke-RestMethod -Uri "https://api.telegram.org/bot$TelegramBotToken/sendMessage" -Method Post -Body $body -TimeoutSec 10 | Out-Null
        } catch { Write-Log "Gui Telegram that bai: $($_.Exception.Message)" "WARN" }
    }
}

function Get-FailoverState {
    if (Test-Path $StateFile) { return (Get-Content $StateFile -Raw).Trim() }
    return "PASSIVE"
}

function Set-FailoverState([string]$State) {
    Set-Content -Path $StateFile -Value $State -Encoding ASCII
    Write-Log "Trang thai -> $State"
}

function Test-Health([string]$Url, [int]$TimeoutSec = 5) {
    try {
        $r = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec $TimeoutSec
        return ($r.StatusCode -eq 200)
    } catch { return $false }
}

function Test-Internet {
    # Kiem tra chinh may nay con ra Internet (tranh chuyen nham khi mang may du phong bi mat)
    foreach ($h in @("1.1.1.1", "8.8.8.8")) {
        $c = New-Object Net.Sockets.TcpClient
        try { if ($c.ConnectAsync($h, 443).Wait(3000)) { return $true } } catch {} finally { $c.Close() }
    }
    return $false
}

function Export-Snapshot([string]$DestDir) {
    # Chup database + thu muc file cua may nay vao $DestDir, ghi manifest.json cuoi cung.
    New-Item -ItemType Directory -Force -Path $DestDir | Out-Null
    $ok = $true
    foreach ($rel in $Databases) {
        $src  = Join-Path $ProjectRoot $rel
        $dest = Join-Path $DestDir (Split-Path $rel -Leaf)
        $err = & $Python "$PSScriptRoot\snapshot_db.py" snapshot $src $dest 2>&1
        if ($LASTEXITCODE -ne 0) { Write-Log "Chup $rel that bai: $err" "ERROR"; $ok = $false }
    }
    foreach ($rel in $Folders) {
        $src = Join-Path $ProjectRoot $rel
        if (-not (Test-Path $src)) { continue }
        $dest = Join-Path $DestDir ("files\" + ($rel -replace '[\\/]', '_'))
        # /MIR: ban chup giong het thu muc goc. Ma thoat robocopy < 8 la thanh cong.
        robocopy $src $dest /MIR /R:1 /W:1 /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) { Write-Log "Chup thu muc $rel that bai (robocopy $LASTEXITCODE)" "ERROR"; $ok = $false }
    }
    if ($ok) {
        @{ host = $env:COMPUTERNAME; created_at = (Get-Date).ToString("o") } |
            ConvertTo-Json | Set-Content -Path (Join-Path $DestDir "manifest.json") -Encoding UTF8
    }
    return $ok
}

function Import-Snapshot([string]$SrcDir) {
    # Thay database + thu muc file cua may nay bang ban chup trong $SrcDir.
    # Backend tren may nay PHAI dang tat.
    if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) {
        Write-Log "Backend dang chay tren may nay - khong the thay file database." "ERROR"
        return $false
    }
    $ok = $true
    foreach ($rel in $Databases) {
        $src  = Join-Path $SrcDir (Split-Path $rel -Leaf)
        $dest = Join-Path $ProjectRoot $rel
        $tmp  = "$dest.incoming"
        try {
            New-Item -ItemType Directory -Force -Path (Split-Path $dest) | Out-Null
            Copy-Item $src $tmp -Force -ErrorAction Stop
            $err = & $Python "$PSScriptRoot\snapshot_db.py" check $tmp 2>&1
            if ($LASTEXITCODE -ne 0) { throw "file tai ve bi loi: $err" }
            # Xoa WAL/SHM cu, neu de lai se lam hong database moi
            Remove-Item "$dest-wal", "$dest-shm" -Force -ErrorAction SilentlyContinue
            Move-Item $tmp $dest -Force -ErrorAction Stop
        } catch {
            Write-Log "Nhap $rel that bai: $($_.Exception.Message)" "ERROR"
            Remove-Item $tmp -Force -ErrorAction SilentlyContinue
            $ok = $false
        }
    }
    foreach ($rel in $Folders) {
        $src = Join-Path $SrcDir ("files\" + ($rel -replace '[\\/]', '_'))
        if (-not (Test-Path $src)) { continue }
        robocopy $src (Join-Path $ProjectRoot $rel) /MIR /R:1 /W:1 /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) { Write-Log "Nhap thu muc $rel that bai (robocopy $LASTEXITCODE)" "ERROR"; $ok = $false }
    }
    return $ok
}

function Start-LocalBackend {
    if (Test-Health $LocalHealthUrl) { return $true }
    Write-Log "Khoi dong backend tren may nay..."
    $backendDir = Join-Path $ProjectRoot "backend"
    Start-Process -FilePath $Python -ArgumentList "run.py" -WorkingDirectory $backendDir -WindowStyle Minimized | Out-Null
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Seconds 2
        if (Test-Health $LocalHealthUrl) { Write-Log "Backend da san sang."; return $true }
    }
    Write-Log "Backend khong khoi dong duoc sau 60 giay." "ERROR"
    return $false
}

function Stop-LocalBackend {
    $conns = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
    foreach ($c in $conns) {
        # uvicorn reload=True tao cay tien trinh python (venv launcher -> reloader -> worker).
        # Leo len tien trinh python cao nhat roi dung ca cay bang taskkill /T.
        $top = $c.OwningProcess
        while ($true) {
            $parent = (Get-CimInstance Win32_Process -Filter "ProcessId=$top" -ErrorAction SilentlyContinue).ParentProcessId
            $pp = if ($parent) { Get-Process -Id $parent -ErrorAction SilentlyContinue }
            if ($pp -and $pp.ProcessName -like "python*") { $top = $parent } else { break }
        }
        taskkill /T /F /PID $top 2>&1 | Out-Null
    }
    Write-Log "Da dung backend tren may nay."
}
