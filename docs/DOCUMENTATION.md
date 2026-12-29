# Project Documentation

**Title:** Interactive Spacecraft Telemetry Anomaly Investigation and Root-Cause Analysis
**Team:** 289 – Subash M, Naveen R, Bharanidharan R  **Mentor:** Premkumar K
**Institution:** Saveetha Engineering College, Chennai, India  **Department:** Information Technology  **Domain:** AI and Machine Learning

> **Scope statement.** Everything in this document describes software that exists in this repository and was executed (see §12).
> Results obtained on **simulated** data describe the simulator only. No claim is made about performance on real spacecraft telemetry.
> Anomaly scores, correlations and candidate rankings are statistical associations and **do not prove the physical cause** of a fault.

---

## 1. Project overview

The application analyses multivariate spacecraft telemetry (temperature, voltage, current, sensor readings), detects statistically unusual behaviour with an
Isolation Forest, studies how channels relate to each other during anomalies, and ranks the channels that are most associated with each anomaly (root-cause
*candidates*), showing the evidence behind every ranking. A React dashboard visualises the results and a report module exports PDF and CSV files.
Simulated telemetry with labelled injected faults is built in; real data can be uploaded as CSV.

## 2. Problem statement

Spacecraft report their condition through large numbers of telemetry channels. Limit-based monitoring checks each channel on its own and can miss anomalies
that stay within limits or appear only as a temporal pattern or an unusual relationship between channels. Even when an anomaly is detected, engineers still have to
decide which channel or subsystem to examine first. The problem addressed here is to detect abnormal multivariate telemetry behaviour and to support its
investigation by ranking possible contributing parameters, while being explicit that the ranking is evidence for investigation and not a diagnosis.

## 3. Objectives

1. Detect unusual patterns in spacecraft telemetry.
2. Preprocess and analyse telemetry datasets (validation, cleaning, scaling).
3. Apply machine learning and time-series analysis.
4. Perform multivariate analysis of channel relationships.
5. Identify and rank possible contributing factors, with supporting evidence.
6. Provide an interactive dashboard and exportable reports.
7. Keep the system testable, reproducible and ready for real CSV data.

## 4. Existing system (typical practice)

- **Out-of-limits monitoring:** an alarm when a channel crosses predefined limits; transparent but per-channel, and blind to in-limit or multi-channel patterns.
- **Manual investigation:** engineers inspect plots and statistics after an alert.
- **Research detectors** (e.g. LSTM-based models) often stop at reporting that an anomaly occurred.

## 5. Proposed system

An end-to-end pipeline: **collect/simulate → validate → preprocess → detect (Isolation Forest on temporal features) → group into intervals →
multivariate analysis → root-cause candidate ranking with evidence → dashboard and reports**. The system is read-only with respect to any spacecraft: it analyses
recorded data and never sends commands.

## 6. System architecture

![Architecture](architecture.png)

- **Frontend** – React 18 + Vite; seven pages, one centralised API client (`services/api.js`), shared state (`context/AppContext.jsx`), Recharts for charts.
  In development Vite proxies `/api` to the backend, so no CORS configuration is needed (CORS is nevertheless configured on the backend).
- **Backend** – FastAPI with layered structure: *routes* (HTTP) → *services* (business logic) → *ml* (algorithms) → *models/storage* (persistence).
  Pydantic validates all request bodies and query parameters; custom exceptions map to consistent JSON errors.
- **Persistence** – SQLAlchemy 2 (SQLite by default). Metadata, configuration, anomaly intervals and investigation results are stored in tables.
  The bulk telemetry values and per-record scores are stored as CSV files in `backend/data/` (simple, portable, and fast to read with Pandas).

## 7. Module descriptions

| Module | What it does | Main code |
|---|---|---|
| 1. Telemetry data management | Simulated data generator; CSV upload; validation (encoding, timestamp detection/parsing, numeric channel detection, minimum rows, size limit); dataset info | `services/simulator.py`, `services/preprocessing.py` (`validate_*`), `routes/datasets.py` |
| 2. Data preprocessing | Sort, duplicate-timestamp removal, gap filling (linear interpolation, edge fill, limited by *max gap*), removal of unfillable rows, sampling-interval statistics, outlier inspection (IQR and robust z; *reported, not removed*), scaling statistics | `services/preprocessing.py` (`preprocess`) |
| 3. Anomaly detection | Isolation Forest on standardised value, first difference and rolling std per channel; configurable contamination, trees, window, training fraction, seed, merge gap, minimum interval length, channel subset; anomaly score, normal/anomalous flag, intervals with severity; results saved | `ml/features.py`, `ml/detector.py`, `ml/intervals.py` |
| 4. Multivariate analysis | Pearson correlation matrices (all / normal / anomalous / change), normal-vs-anomalous channel comparison, largest correlation changes, Mahalanobis distance per interval | `ml/multivariate.py` |
| 5. Root-cause candidate investigation | Per-anomaly ranking of channels with deviation from baseline, before/during/after means, onset lead, score ablation, relative evidence index and a plain-language explanation | `ml/rootcause.py` |
| 6. Dashboard | KPIs, four channel charts with anomaly markers/bands, score chart with threshold, severity indicators, candidate ranking, correlation heatmap, recent anomaly table, date/time filter, dataset/analysis selection | `frontend/src/pages/Dashboard.jsx` |
| 7. Report generation | PDF report (dataset info, preprocessing, model configuration, summary, anomaly table, candidate rankings, evaluation if labels exist, limitations); CSV export of intervals and anomalous records | `services/report_service.py`, `routes/reports.py` |
| 8. Settings | Default detection/simulation parameters (persisted), API health status, validation messages, reset (analyses or everything) with confirmation | `routes/settings.py`, `pages/Settings.jsx` |

Pages: Dashboard · Telemetry Data · Anomaly Detection · Root-Cause Investigation · Analytics · Reports · Settings.

## 8. Data flow

1. **Ingest** – `POST /api/datasets/simulate` or `/upload` → validation → raw CSV stored → `datasets` row (with validation report).
2. **Preprocess** – `POST /api/datasets/{id}/preprocess` (also runs automatically before the first analysis) → cleaned CSV + `preprocess_report`.
3. **Analyse** – `POST /api/analyses` → load cleaned data → features → fit scaler and Isolation Forest on the training portion → score all records →
   flag → intervals → multivariate/root-cause investigation → store `analyses`, `anomalies`, `investigations` rows and the per-record scores CSV.
4. **Explore** – the frontend reads `/stats`, `/series` (down-sampled; flagged points are always kept), `/anomalies`, `/investigation`, `/analytics`, `/evaluation`.
5. **Report** – `/reports/{id}/pdf`, `/anomalies.csv`, `/records.csv` are built on demand from the stored results.

Every number on the dashboard is read from these backend responses; the frontend computes nothing that is presented as an analysis result
(it only formats values, and standardises channel values for the context chart using the baseline returned by the backend).

## 9. Algorithms

### 9.1 Simulated telemetry (`services/simulator.py`)
A 90-minute orbit (at 60 s sampling: 90 samples per orbit). A smoothed sunlight factor *s(t)* drives
`temperature = 20 + 10·s + noise`, `voltage = 28.4 − 1.0·(1 − s) + noise`, `current = 3.2 + 1.0·s + 0.6·duty + noise`,
`sensor = 100 + 0.5·(temperature − 20) + 2.5·sin(2·phase) + noise`. Up to *N* non-overlapping faults are injected after the first 20 % of the data:
`thermal_drift` (temperature ↑, current ↑, voltage ↓), `voltage_sag`, `current_surge`, `sensor_fault`. Ground-truth columns `label`, `fault_channel`, `anomaly_type`
are stored for evaluation only and are never used for detection. Same seed → identical data.

### 9.2 Preprocessing
Missing values: linear interpolation inside gaps up to *max gap* samples, forward/backward fill at the edges (same limit); remaining rows are dropped and counted.
Standardisation: `z = (x − μ) / σ`, with μ and σ fitted on the **training portion only** inside the detector (the preprocessing report also shows whole-dataset
statistics for display).

### 9.3 Features and Isolation Forest (`ml/features.py`, `ml/detector.py`)
For each channel: `z` (standardised value), `Δz` (first difference) and the rolling standard deviation of `z` over *window* samples. These give the otherwise
point-wise forest some temporal context. An `IsolationForest(n_estimators, contamination, random_state)` is fitted on the first *train_fraction* of records.
Anomaly score = `−score_samples(x)` (higher = more anomalous). Threshold τ = the `(1 − contamination)` quantile of the **training** scores; a record is flagged if score > τ.

### 9.4 Intervals and severity (`ml/intervals.py`)
Flagged records separated by at most *merge_gap* samples are merged; intervals shorter than *min_interval_length* are discarded.
Severity index = `clip((peak − τ) / (max_score − τ), 0, 1)` → Low (<0.25), Medium (<0.5), High (<0.75), Critical. This is **relative to the dataset** and is not an engineering severity.

### 9.5 Multivariate analysis (`ml/multivariate.py`)
Pearson correlation of all records, of "normal" records (outside all intervals, padded) and of records inside anomaly intervals; their difference; per-channel
standardised difference of means; and the Mahalanobis distance of each interval’s mean vector from the normal distribution.

### 9.6 Root-cause candidate ranking (`ml/rootcause.py`)
For each interval, with a robust baseline (median and 1.4826·MAD of normal records):

- **Deviation** = (mean during − baseline median) / baseline spread; also the peak deviation, and the means before / during / after.
- **Onset lead** = samples between the first moment the channel’s |robust z| > 3 for two consecutive samples and the interval start (positive = it deviated before the interval was flagged).
- **Score drop fraction** (ablation) = share of the interval’s excess anomaly score that disappears when the channel’s features are replaced by their normal (median) values.
- **Evidence index** = 0.5·|deviation| / max|deviation| + 0.5·score-drop / max score-drop (maxima over channels of the same anomaly).

The evidence index is a *relative ranking index within one anomaly*. It is **not** a probability, a confidence level or a measure of causation, and the UI labels it that way.
Lead time and recovery are shown as separate evidence and are not folded into the score.

### 9.7 Evaluation (`ml/evaluation.py`)
Only possible when a `label` column exists (simulated data). The model is fitted on the leading *train_fraction* of records and metrics are computed on the **held-out remainder**:
point-level precision, recall, F1 and false-positive rate; event-level recall (injected events overlapped by a detected interval) and precision; and root-cause hit rate
(is the injected primary fault channel ranked first / in the top three for a detected interval that overlaps the fault).

## 10. Database design

| Table | Key columns |
|---|---|
| `datasets` | id, name, source (`simulated`/`upload`), n_records, channels (JSON), has_ground_truth, time_start/end, validation_report (JSON), preprocess_report (JSON), created_at |
| `analyses` | id, dataset_id → datasets (cascade), status, config (JSON), summary (JSON), created_at |
| `anomalies` | id, analysis_id → analyses (cascade), start/end index and time, n_points, n_flagged, peak_score, mean_score, severity_index, severity |
| `investigations` | id, analysis_id, anomaly_id → anomalies (cascade), candidates (JSON list), method (JSON) |
| `app_settings` | key, value (JSON) – stores the default configuration |

Files: `data/datasets/{id}_raw.csv`, `{id}_clean.csv`; `data/analyses/{id}_points.csv` (timestamp, channels, score, is_anomaly, optional truth columns).
Only portable SQLAlchemy types are used, so moving to MySQL means changing `DATABASE_URL` (and installing `pymysql`). *MySQL has not been tested in this project.*

## 11. API documentation

Interactive documentation (Swagger UI) is served at **/docs** (OpenAPI JSON at `/openapi.json`). Base path: `/api`.

| Method | Endpoint | Purpose | Success |
|---|---|---|---|
| GET | `/health` | API, database status and counts | 200 |
| GET | `/datasets` | List datasets | 200 |
| POST | `/datasets/simulate` | Generate simulated dataset | 201 |
| POST | `/datasets/upload` | Upload CSV (multipart `file`, optional `name`) | 201 |
| GET | `/datasets/{id}` | Dataset details and reports | 200 |
| GET | `/datasets/{id}/data` | Paged records (`offset`, `limit`, `start`, `end`) | 200 |
| POST | `/datasets/{id}/preprocess` | Run preprocessing | 200 |
| DELETE | `/datasets/{id}` | Delete dataset and its analyses | 204 |
| POST | `/analyses` | Run anomaly detection + investigation | 201 |
| GET | `/analyses` | List (`dataset_id` optional) | 200 |
| GET | `/analyses/{id}` | Analysis with summary | 200 |
| DELETE | `/analyses/{id}` | Delete analysis | 204 |
| GET | `/analyses/{id}/anomalies` | Intervals (`start`, `end`, `severity`, `limit`) | 200 |
| GET | `/analyses/{id}/series` | Chart data (`start`, `end`, `max_points`) | 200 |
| GET | `/analyses/{id}/stats` | KPIs for an optional time range | 200 |
| GET | `/analyses/{id}/investigation` | Root-cause candidates (`anomaly_id` optional) | 200 |
| GET | `/analyses/{id}/analytics` | Correlations, comparisons, histogram | 200 |
| GET | `/analyses/{id}/evaluation` | Metrics against ground truth, if labelled | 200 |
| GET | `/reports/{id}/summary`, `/pdf`, `/anomalies.csv`, `/records.csv` | Report data and downloads | 200 |
| GET / PUT | `/settings` | Default configuration | 200 |
| POST | `/reset` | `{scope: "analyses"\|"all", confirm: true}` | 200 |

Errors use one JSON shape: `{"error": "<code>", "message": "<human readable>", "details": ...}` with status 404 (not found), 413 (file too large),
422 (validation: bad CSV or parameters), 500 (unexpected, details are logged server-side only).

## 12. Testing documentation

All tests below were **executed**; results are from the final run on the development machine (Linux, Python 3.12, Node 22).
They have **not** been run on Windows 11.

| Suite | Command | Result |
|---|---|---|
| Backend – simulator, CSV validation, preprocessing, detection, root-cause, multivariate, evaluation, API endpoints, reports, settings/reset, database CRUD and cascades | `pytest` (in `backend`) | **59 passed** (also 59 passed on pandas 2.2.3 / NumPy 1.26.4 / scikit-learn 1.5.2) |
| Frontend – API client, components, form validation, chart helpers, pages with mocked API | `npm test` | **30 passed** |
| Frontend ⇄ backend integration (real HTTP, full workflow incl. PDF/CSV and error cases) | `npm run test:integration` | **1 passed** |
| Real-browser end-to-end (Chromium via Playwright, 15 steps, console-error check) | `python e2e/e2e_browser_test.py` | **15/15 passed, 0 console errors** |
| Production build | `npm run build` | succeeds |

What the tests cover: valid and invalid CSV uploads (empty file, wrong extension, binary content, no timestamp column, too few rows, non-numeric values,
invalid timestamps, oversize file); duplicate and missing-value handling; reproducibility of simulation and detection; scaler fitted only on training data; contamination
control; interval merging; severity mapping; controlled shifts that must rank the shifted channel first; every endpoint including 404/422 paths; downsampling that keeps all flagged points;
time-range filtering; report file validity; cascade deletion; dashboard KPIs equal to backend values; all navigation links; confirmation dialogs.

### Measured detection and ranking behaviour on simulated data (not real telemetry)
Setup: 2 000 records, 4 injected faults, default settings except training fraction 0.2 (model fitted on the first 400 fault-free records, metrics on the remaining 1 600), seeds 42, 1, 2, 3, 4, 5.
Produced with the API (`/analyses/{id}/evaluation`) on the final code.

| Seed | Intervals | Precision | Recall | F1 | FPR | Injected events detected | Detected intervals overlapping a fault | Fault channel ranked 1st / top-3 |
|---|---|---|---|---|---|---|---|---|
| 42 | 8 | 0.60 | 0.57 | 0.58 | 0.022 | 4/4 | 6/7 | 5/6 · 6/6 |
| 1 | 10 | 0.74 | 0.50 | 0.60 | 0.013 | 4/4 | 7/8 | 5/7 · 7/7 |
| 2 | 10 | 0.66 | 0.45 | 0.53 | 0.019 | 4/4 | 7/9 | 6/7 · 7/7 |
| 3 | 8 | 0.66 | 0.56 | 0.61 | 0.022 | 4/4 | 5/8 | 5/5 · 5/5 |
| 4 | 12 | 0.57 | 0.50 | 0.53 | 0.030 | 4/4 | 7/11 | 6/7 · 7/7 |
| 5 | 10 | 0.51 | 0.49 | 0.50 | 0.024 | 4/4 | 6/9 | 4/6 · 6/6 |
| **Mean / total** | | **0.62** | **0.51** | **0.56** | **0.022** | **24/24** | **38/52** | **31/38 · 38/38** |

Reading these numbers honestly: on this simulator every injected fault is hit by at least one detected interval, but point-level recall is only about half
(the forest flags the most extreme part of each fault, not all of it) and about a quarter of detected intervals do not overlap a fault. The fault channel
is usually ranked first, which is expected because the injected faults are strong and dominated by one channel; correlated faults (e.g. `thermal_drift` also raises current)
show why the output is a *candidate list*. These figures say nothing about real spacecraft data. Defaults for `merge_gap` (6) and `min_interval_length` (3) were chosen after
comparing a few values on seeds 1–5 of this simulator, so the figures are not a fully independent test.

## 13. Limitations

- Unsupervised detection: “anomalous” means statistically unusual relative to the training portion, not necessarily faulty; operating-mode changes and commands that are not in the data can look anomalous.
- Isolation Forest scores points using engineered temporal features; slow drifts that stay inside the normal range can be missed, and the contamination setting directly controls how many records are flagged.
- Severity is relative to the largest score in the same dataset.
- Candidate rankings depend on the model and on the baseline; strongly coupled channels share the blame, so the top-ranked channel is not necessarily the origin. Correlation and temporal precedence do not establish causation.
- Simulated data are simple (four channels, one orbit pattern, four fault types). The reported metrics describe the simulator only.
- Uploaded files need an explicit timestamp column in a parseable text format (epoch numbers are not supported) and at least 50 valid rows; the limit is 20 MB.
- Analysis runs synchronously inside the request (about 0.5–0.7 s for 2 000 records on the development machine); very large datasets would need a background job queue.
- No authentication or multi-user support. MySQL support is designed for but untested. The Windows scripts were not executed on Windows.

## 14. Future enhancements

Streaming/real-time ingestion; models that use command and operating-mode information; additional detectors (LSTM autoencoders, One-Class SVM, change-point detection) behind the same interface;
SHAP-style attribution for non-reconstruction models; labelled-data feedback and learned scoring; background job queue; user accounts and audit log; MySQL/PostgreSQL deployment and Docker packaging;
usability study with engineers; comparison against limit-based and published baselines on public spacecraft datasets.

## 15. Design decisions and assumptions

1. **SQLAlchemy** was added (not in the requested list) so SQLite can be replaced by MySQL without code changes.
2. Large telemetry arrays live in CSV files, metadata in the database – keeps the schema small and reads fast.
3. Ground-truth columns are excluded from detection and from report exports.
4. The default training fraction in the UI is 1.0 (typical for real, unlabelled data); for the labelled simulator use 0.2 so injected faults stay out of training. The Detection page shows a hint.
5. The evidence index uses equal weights on purpose (no tunable weights to over-fit) and is documented as relative, not probabilistic.
6. Vite proxy instead of hard-coded backend URL in the frontend; `VITE_API_URL` overrides it.

## 16. Requirement checklist

| # | Deliverable | Status |
|---|---|---|
| 1–2 | Complete backend and frontend source | Done |
| 3 | Working ML anomaly-detection pipeline | Done |
| 4 | Working FastAPI APIs (Swagger at `/docs`) | Done |
| 5 | Working React dashboard (7 pages) | Done |
| 6 | CSV upload with validation | Done (valid and invalid files tested) |
| 7 | Root-cause candidate investigation with evidence | Done |
| 8 | Analytics visualisations | Done |
| 9 | PDF report generation + CSV exports | Done |
| 10 | Database integration (SQLite, MySQL-ready) | Done (MySQL untested) |
| 11 | Automated tests | Done – see §12 |
| 12 | README with Windows setup commands | Done (commands not executed on Windows) |
| 13 | Architecture diagram | `docs/architecture.png` |
| 14 | Mini-project documentation | This file |
