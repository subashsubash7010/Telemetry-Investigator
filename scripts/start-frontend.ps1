# Starts the React dev server on http://localhost:5173 (proxies /api to the backend on port 8000)
$root = Split-Path -Parent $PSScriptRoot
Set-Location "$root\frontend"
npm run dev
