# LOGIX: backend va 3 ta panelni ishga tushiradi
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
function Check($what) { if ($LASTEXITCODE -ne 0) { Write-Host "XATO: $what. Skrinshot qiling." -ForegroundColor Red; exit 1 } }

foreach ($tool in "python", "npm") {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) { Write-Host "$tool o'rnatilmagan." -ForegroundColor Red; exit 1 }
}
if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) {
    Write-Host "8000-port band: eski backend oynasini yoping va qayta urining." -ForegroundColor Red; exit 1
}

Set-Location "$root\backend"
$py = "$root\backend\.venv\Scripts\python.exe"
# Ko'chirilgan .venv ishlamaydi: tekshirib, kerak bo'lsa qayta yaratamiz.
$ok = $false
if (Test-Path $py) { try { & $py -c "import sys" 2>$null; $ok = ($LASTEXITCODE -eq 0) } catch {} }
if (-not $ok) { if (Test-Path .venv) { Remove-Item .venv -Recurse -Force }; python -m venv .venv; Check "venv" }
& $py -m pip install -q -r requirements.txt; Check "pip install"
& $py manage.py migrate -v 0; Check "migrate"
& $py manage.py demo
if ($LASTEXITCODE -ne 0) { Write-Host "Sinov hisoblari yaratilmadi (lokal rejim emas)." -ForegroundColor Yellow }

foreach ($panel in "admin-panel", "director-panel", "driver-panel") {
    $dir = "$root\frontend\$panel"
    Set-Location $dir
    if (-not (Test-Path "node_modules\.bin\vite.cmd")) { Write-Host "$panel o'rnatilmoqda..."; npm install; Check "npm install ($panel)" }
    Start-Process powershell -WorkingDirectory $dir -ArgumentList "-NoExit", "-Command", "npm run dev"
}

Set-Location "$root\backend"
Write-Host ""
Write-Host "Admin:     http://localhost:5173   admin@demo.uz" -ForegroundColor Green
Write-Host "Director:  http://localhost:5174   direktor@demo.uz" -ForegroundColor Green
Write-Host "Haydovchi: http://localhost:5175   haydovchi@demo.uz" -ForegroundColor Green
Write-Host "Parol (hammasiga): Logix#2026" -ForegroundColor Green
Write-Host ""
Start-Process "http://localhost:5175"
& $py manage.py runserver 127.0.0.1:8000
