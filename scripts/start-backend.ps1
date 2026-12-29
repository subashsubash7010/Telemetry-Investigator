# Starts the FastAPI backend on http://127.0.0.1:8000  (Swagger UI: http://127.0.0.1:8000/docs)
$root = Split-Path -Parent $PSScriptRoot
Set-Location "$root\backend"
& ".\.venv\Scripts\python.exe" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
