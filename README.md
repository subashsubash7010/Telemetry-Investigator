# Interactive Spacecraft Telemetry Anomaly Investigation and Root-Cause Analysis

**Team 289 · Department of Information Technology · Saveetha Engineering College, Chennai**
Mentor: Premkumar K · Domain: Artificial Intelligence and Machine Learning

A full-stack application that analyses spacecraft telemetry (temperature, voltage, current, sensor readings), detects
abnormal behaviour with an **Isolation Forest**, studies relationships between channels, and ranks **root-cause
candidates** with the evidence behind every ranking. It works on **simulated telemetry** out of the box and accepts
**CSV uploads** for real datasets.

> **Important:** anomaly scores, correlations and candidate rankings are *statistical associations*. They do **not** prove
> the physical cause of a spacecraft fault. The application says so wherever rankings are shown.

| Layer | Technology |
|---|---|
| Backend | Python 3.11+, FastAPI, Pandas, NumPy, Scikit-learn, Pydantic, SQLAlchemy, ReportLab |
| Frontend | React 18, Vite, React Router, Recharts, plain CSS |
| Database | SQLite (default) – MySQL-ready through SQLAlchemy |
| Tests | Pytest (backend), Vitest + Testing Library (frontend), Playwright browser script (optional) |

Full documentation for the project review: [`docs/DOCUMENTATION.md`](docs/DOCUMENTATION.md).
Architecture diagram: [`docs/architecture.png`](docs/architecture.png). Screenshots: [`docs/screenshots`](docs/screenshots).

---

## 1. Prerequisites (Windows 11)

1. **Python 3.11 or newer** – https://www.python.org/downloads/ (tick *“Add python.exe to PATH”* in the installer).
   Check: `python --version`
2. **Node.js 20 LTS or newer** (includes npm) – https://nodejs.org/ . Check: `node --version` and `npm --version`
3. **Visual Studio Code** (optional but recommended) with the *Python* extension.

## 2. One-time setup (PowerShell, from the project root)

```powershell
cd path\to\spacecraft-telemetry-app

# If PowerShell blocks scripts, allow them for this window only:
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

.\scripts\setup.ps1
```

`setup.ps1` creates `backend\.venv`, installs `backend\requirements-dev.txt` and runs `npm install` in `frontend\`.

<details>
<summary>Manual setup (same thing, step by step)</summary>

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
cd ..\frontend
npm install
```
</details>

## 3. Run the application (two PowerShell terminals)

**Terminal 1 – backend**
```powershell
.\scripts\start-backend.ps1
```
(equivalent: `cd backend; .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000`)

- API: http://127.0.0.1:8000  ·  Swagger UI: http://127.0.0.1:8000/docs  ·  Health: http://127.0.0.1:8000/api/health

**Terminal 2 – frontend**
```powershell
.\scripts\start-frontend.ps1
```
(equivalent: `cd frontend; npm run dev`)

- App: **http://localhost:5173** (the dev server proxies `/api` to the backend, so no CORS setup is needed).

The SQLite database and data folders are created automatically in `backend\data\` on first start.

## 4. Try it (2-minute demo)

1. Open http://localhost:5173 → **Telemetry Data** → *Generate dataset* (defaults are fine) → *Run preprocessing*.
2. **Anomaly Detection** → set **Training fraction** to `0.2` (keeps the injected faults out of the training data) → *Run anomaly detection*.
3. **Dashboard** – KPIs, four telemetry charts with anomaly markers, score chart, heatmap, root-cause ranking, recent anomalies, date/time filter.
4. **Root-Cause Investigation** – pick an anomaly, click a candidate row for its explanation and supporting evidence.
5. **Analytics** – correlation heatmaps (all / normal / anomalous / change), unusual combinations, and the evaluation against the simulator’s ground-truth labels.
6. **Reports** – download the PDF report and CSV exports.
7. **Settings** – default parameters, API health, reset.

### Using your own CSV
Needs a timestamp column (`timestamp`, `time`, `datetime`, `date` …, ISO-like format such as `2025-01-01 00:00:00`) and one or more numeric columns:

```csv
timestamp,temperature,voltage,current,sensor_reading
2025-01-01 00:00:00,21.4,28.3,3.9,100.2
2025-01-01 00:01:00,21.5,28.3,3.9,100.4
```
Missing or non-numeric values, duplicate timestamps and invalid timestamps are handled and reported. At least 50 valid rows are required (max 20 MB).
An optional `label` column with 0/1 values enables evaluation against ground truth.

## 5. Tests

```powershell
.\scripts\run-tests.ps1          # backend (pytest) + frontend (vitest)
```
or separately:
```powershell
cd backend;  .\.venv\Scripts\python.exe -m pytest          # 59 tests
cd frontend; npm test                                      # 30 tests
cd frontend; npm run test:integration                      # needs the backend running on :8000 (skips otherwise)
```
An optional real-browser end-to-end script is in [`e2e/`](e2e/README.md).

## 6. Configuration

Copy `backend\.env.example` to `backend\.env` to change defaults (`DATABASE_URL`, `CORS_ORIGINS`, `MAX_UPLOAD_MB`, `LOG_LEVEL`, …).
To use **MySQL** later: `pip install pymysql`, create an empty database, and set
`DATABASE_URL=mysql+pymysql://user:password@localhost:3306/telemetry` (tables are created automatically).

## 7. Troubleshooting

| Problem | Fix |
|---|---|
| `python` is not recognised | Reinstall Python with *Add to PATH*, or use `py -3.11` instead of `python`. |
| `running scripts is disabled on this system` | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` (current window only). |
| `Activate.ps1 cannot be loaded` | Same fix as above, or call `.\.venv\Scripts\python.exe` directly (the scripts do). |
| `pip install` fails building a package | `python -m pip install --upgrade pip`, make sure Python is 3.11+ (64-bit). |
| Frontend shows **“Cannot reach the backend API”** / red “API offline” pill | Start the backend (Terminal 1) and open http://127.0.0.1:8000/api/health. |
| `Port 8000 is already in use` | Close the other process, or run on another port: `--port 8001` and start the frontend with `$env:VITE_BACKEND_URL="http://127.0.0.1:8001"; npm run dev`. |
| `Port 5173 is already in use` | Close the other dev server (Vite tries the next free port; use the URL it prints). |
| Upload says “No timestamp column found” | Name the time column `timestamp` and use an ISO-style date such as `2025-01-01 00:00:00`. |
| Upload says “Too few valid records” | The file needs at least 50 valid rows. |
| Database seems corrupted / want a clean slate | Stop the backend, delete `backend\data\telemetry.db` and the `backend\data\datasets` and `analyses` folders, restart. Or use *Settings → Reset*. |
| `npm install` errors about versions | Use Node.js 20 LTS or newer. |

## 8. Project structure

```
spacecraft-telemetry-app/
|-- backend/
|   |-- app/
|   |   |-- main.py, config.py, database.py
|   |   |-- models/       SQLAlchemy entities
|   |   |-- schemas/      Pydantic request and response models
|   |   |-- routes/       Health, dataset, analysis, report, and settings APIs
|   |   |-- services/     Simulation, preprocessing, analysis, reports, and storage
|   |   |-- ml/           Features, detection, evaluation, intervals, and root-cause analysis
|   |   `-- utils/        Errors, logging, and serialization
|   |-- tests/            Backend pytest suite
|   |-- data/             Runtime database and uploaded/generated telemetry (not committed)
|   |-- .env.example      Example backend configuration
|   |-- requirements.txt  Runtime Python dependencies
|   |-- requirements-dev.txt
|   `-- pytest.ini
|-- frontend/
|   |-- public/           Static assets
|   |-- src/
|   |   |-- components/   Reusable UI components
|   |   |-- context/      Application state
|   |   |-- hooks/        Reusable React hooks
|   |   |-- layouts/      Shared page layouts
|   |   |-- pages/        Dashboard, analytics, data, detection, reports, settings
|   |   |-- services/     Backend API client
|   |   |-- test/         Vitest and Testing Library tests
|   |   |-- utils/        Formatting, forms, and chart helpers
|   |   |-- App.jsx
|   |   |-- index.css
|   |   `-- main.jsx
|   |-- .env.example      Example frontend configuration
|   |-- package.json
|   |-- package-lock.json
|   `-- vite.config.js
|-- docs/
|   |-- DOCUMENTATION.md  Detailed project documentation
|   |-- architecture.png
|   `-- screenshots/
|-- e2e/                  Optional Playwright browser test and instructions
|-- scripts/              PowerShell setup, start, and test helpers
|-- .gitignore
`-- README.md
```

Generated files such as Python virtual environments, `node_modules`, build output, local `.env` files, SQLite databases, and runtime telemetry data are excluded from Git.

## 9. Verification status

All of the following were **actually executed** on the machine used to build the project (Linux, Python 3.12, Node 22):
backend 59/59 tests, frontend 30/30 unit tests, frontend↔backend integration test, 15-step real-browser (Chromium) end-to-end run with
0 console errors, and a production `npm run build`. The backend suite was also run on pandas 2.2 / NumPy 1.26 / scikit-learn 1.5.
The **PowerShell scripts and Windows-specific instructions have not been executed on Windows 11** (no Windows machine was available) –
they only wrap the commands above, which you can also run manually.
