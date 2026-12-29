# Gmail orqali haqiqiy xat yuborishni sozlaydi. Ma'lumot faqat .env faylida qoladi.
$envFile = Join-Path $PSScriptRoot ".env"
if (-not (Test-Path $envFile)) { Write-Host "Avval START.bat ni bir marta ishga tushiring." -ForegroundColor Red; exit 1 }
Write-Host "Google hisobida 2 bosqichli tekshiruvni yoqing va 'App password' yarating."
$mail = (Read-Host "Gmail manzilingiz").Trim()
$secure = Read-Host "App password (16 belgi)" -AsSecureString
$pass = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)) -replace " ", ""
$lines = @(Get-Content $envFile | Where-Object { $_ -notmatch "^EMAIL_HOST(_USER|_PASSWORD)?=" })
$lines += "EMAIL_HOST=smtp.gmail.com", "EMAIL_HOST_USER=$mail", "EMAIL_HOST_PASSWORD=$pass"
Set-Content $envFile $lines -Encoding ascii
Write-Host "Saqlandi. Backend'ni o'chirib, qayta yoqing." -ForegroundColor Green
