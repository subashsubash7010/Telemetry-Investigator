# One-time setup. Run from the project root:  .\scripts\setup.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

Write-Host "== Backend: virtual environment and dependencies ==" -ForegroundColor Cyan
Set-Location "$root\backend"
if (-not (Test-Path ".venv")) { python -m venv .venv }
& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip
& ".\.venv\Scripts\python.exe" -m pip install -r requirements-dev.txt

Write-Host "== Frontend: npm packages ==" -ForegroundColor Cyan
Set-Location "$root\frontend"
npm install

Write-Host "Setup finished. Start the app with .\scripts\start-backend.ps1 and .\scripts\start-frontend.ps1" -ForegroundColor Green
