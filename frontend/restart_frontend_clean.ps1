$ErrorActionPreference = "SilentlyContinue"

Write-Host "STOP NEXT SERVERS..."
Get-Process node | Stop-Process -Force

Write-Host "CLEAN NEXT CACHE..."
Remove-Item .next -Recurse -Force

Write-Host "START NEXT DEV..."
npm run dev
