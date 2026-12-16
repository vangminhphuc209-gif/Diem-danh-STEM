# Tat cloudflared va cac tac vu du phong tren laptop, de chi VPS nhan truy cap edusams.pro.vn.
# Laptop gio chi la tram camera (chay_tram_truong.bat) gui du lieu len VPS.
# Chay bang quyen Administrator.
$log = Join-Path $PSScriptRoot "..\logs\tat_cloudflared_laptop.log"
Start-Transcript -Path $log -Force | Out-Null
Write-Host "1. Tat cac tac vu du phong EduSAMS (Primary Guard tu bat lai cloudflared)..."
Get-ScheduledTask -TaskName 'EduSAMS*' -ErrorAction SilentlyContinue | ForEach-Object {
    Stop-ScheduledTask -TaskName $_.TaskName -ErrorAction SilentlyContinue
    Disable-ScheduledTask -TaskName $_.TaskName | Out-Null
    Write-Host "   - Da tat: $($_.TaskName)"
}
Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" |
    Where-Object { $_.CommandLine -match 'primary_guard|primary_snapshot' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force; Write-Host "   - Da dung tien trinh $($_.ProcessId)" }
Write-Host "2. Dung va tat tu khoi dong cloudflared..."
Stop-Service cloudflared -Force -ErrorAction SilentlyContinue
Set-Service cloudflared -StartupType Disabled
Get-Process cloudflared -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep 2
$s = Get-Service cloudflared
Write-Host "   cloudflared: $($s.Status) / $($s.StartType)"
Get-ScheduledTask -TaskName 'EduSAMS*' -ErrorAction SilentlyContinue | ForEach-Object { Write-Host "   $($_.TaskName): $($_.State)" }
Write-Host ""
Write-Host "XONG. Muon bat lai (khi laptop lam may chu): Set-Service cloudflared -StartupType Automatic; Start-Service cloudflared; Get-ScheduledTask 'EduSAMS*' | Enable-ScheduledTask"
Stop-Transcript | Out-Null
Start-Sleep 6
