# Ham dang ky Task Scheduler dung chung cho install_primary.ps1 / install_standby.ps1

function Assert-Admin {
    $id = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
    if (-not $id.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        Write-Host "Can chay bang PowerShell 'Run as Administrator'." -ForegroundColor Red
        exit 1
    }
}

function New-ScriptAction([string]$Script) {
    New-ScheduledTaskAction -Execute "powershell.exe" `
        -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$Script`"" `
        -WorkingDirectory (Split-Path $Script)
}

# Task chay lien tuc tu luc khoi dong may, quyen SYSTEM, tu chay lai neu bi tat
function Register-LoopTask([string]$Name, [string]$Script) {
    $settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) `
        -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) `
        -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
    $principal = New-ScheduledTaskPrincipal -UserId "SYSTEM" -LogonType ServiceAccount -RunLevel Highest
    Register-ScheduledTask -TaskName $Name -Action (New-ScriptAction $Script) `
        -Trigger (New-ScheduledTaskTrigger -AtStartup) -Settings $settings -Principal $principal -Force | Out-Null
    Start-ScheduledTask -TaskName $Name
    Write-Host "  + Task '$Name' (chay lien tuc, SYSTEM)" -ForegroundColor Green
}

# Task chay lap lai moi N phut
function Register-RepeatTask([string]$Name, [string]$Script, [int]$Minutes, [switch]$AsCurrentUser) {
    $trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) `
        -RepetitionInterval (New-TimeSpan -Minutes $Minutes)
    $settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit (New-TimeSpan -Minutes 30) `
        -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
    if ($AsCurrentUser) {
        # Chay bang tai khoan dang dang nhap -> dung duoc mat khau mang da luu bang cmdkey
        $principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Highest
        $who = "$env:USERNAME, khi dang dang nhap"
    } else {
        $principal = New-ScheduledTaskPrincipal -UserId "SYSTEM" -LogonType ServiceAccount -RunLevel Highest
        $who = "SYSTEM"
    }
    Register-ScheduledTask -TaskName $Name -Action (New-ScriptAction $Script) `
        -Trigger $trigger -Settings $settings -Principal $principal -Force | Out-Null
    Write-Host "  + Task '$Name' (moi $Minutes phut, $who)" -ForegroundColor Green
}

function Open-Port8000 {
    if (-not (Get-NetFirewallRule -DisplayName "EduSAMS Backend 8000" -ErrorAction SilentlyContinue)) {
        New-NetFirewallRule -DisplayName "EduSAMS Backend 8000" -Direction Inbound -Protocol TCP `
            -LocalPort 8000 -Action Allow -Profile Private, Domain | Out-Null
    }
    Write-Host "  + Firewall: mo cong 8000 trong mang LAN" -ForegroundColor Green
}
