# Runs the backend (pytest) and frontend (vitest) test suites.
$root = Split-Path -Parent $PSScriptRoot
Set-Location "$root\backend"
& ".\.venv\Scripts\python.exe" -m pytest
$backend = $LASTEXITCODE
Set-Location "$root\frontend"
npm test
$frontend = $LASTEXITCODE
Write-Host "Backend exit code: $backend, frontend exit code: $frontend"
if ($backend -ne 0 -or $frontend -ne 0) { exit 1 }
