"""Optional real-browser end-to-end test (Playwright).

Start the backend (port 8000) on an EMPTY database and the frontend dev server (port 5173) first, then run:
    pip install playwright && python -m playwright install chromium
    python e2e/e2e_browser_test.py
It creates datasets and analyses, so do not run it against data you want to keep.
Screenshots are written to a temporary folder that is printed at the end.
"""
import json, os, re, sys, tempfile
TMP = tempfile.mkdtemp(prefix="telemetry_e2e_")
SHOTS = os.path.join(TMP, "shots"); os.makedirs(SHOTS, exist_ok=True)
from playwright.sync_api import sync_playwright, expect

BASE = os.environ.get("E2E_FRONTEND", "http://127.0.0.1:5173")
API = os.environ.get("E2E_API", "http://127.0.0.1:8000/api")
problems, expected_http = [], []
steps = []

def ok(msg): steps.append(msg); print("PASS", msg)

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
    page = ctx.new_page()
    page.set_default_timeout(20000)
    page.on("console", lambda m: problems.append(f"console.{m.type}: {m.text}") if (m.type in ("error", "warning") and "422" not in m.text) else None)
    page.on("pageerror", lambda e: problems.append(f"pageerror: {e}"))
    page.on("requestfailed", lambda r: problems.append(f"requestfailed: {r.url} {r.failure}"))
    page.on("response", lambda r: problems.append(f"http {r.status}: {r.request.method} {r.url}") if (r.status >= 400 and r.url.startswith(BASE) and not (r.status == 422 and r.url.endswith("/api/datasets/upload"))) else None)

    # 1 empty state
    page.goto(BASE)
    expect(page.get_by_text("No telemetry dataset yet")).to_be_visible()
    expect(page.get_by_text("API online")).to_be_visible()
    ok("empty state + API online pill")

    # navigation links all work
    for label, h1 in [("Telemetry Data", "Telemetry Data"), ("Anomaly Detection", "Anomaly Detection"), ("Root-Cause Investigation", None),
                      ("Analytics", None), ("Reports", None), ("Settings", "Settings"), ("Dashboard", None)]:
        page.get_by_role("link", name=label, exact=True).first.click()
        page.wait_for_timeout(300)
    ok("all 7 sidebar links navigate")

    # 2 simulate
    page.get_by_role("link", name="Telemetry Data", exact=True).first.click()
    page.get_by_role("button", name="Generate dataset").click()
    expect(page.get_by_text(re.compile("Simulated dataset .* created with 2,000 records"))).to_be_visible()
    expect(page.get_by_text("Dataset information")).to_be_visible()
    page.get_by_role("button", name="Run preprocessing").click()
    expect(page.get_by_text("Preprocessing finished")).to_be_visible()
    expect(page.get_by_text("Channel statistics and outlier inspection")).to_be_visible()
    page.screenshot(path=os.path.join(SHOTS, "telemetry.png"), full_page=True)
    ok("simulate + preprocess")

    # form validation in UI
    page.get_by_label("Records").fill("5")
    page.get_by_role("button", name="Generate dataset").click()
    expect(page.get_by_text("Must be between 100 and 50000")).to_be_visible()
    page.get_by_label("Records").fill("2000")
    ok("simulation form validation")

    # 3 detection
    page.get_by_role("link", name="Anomaly Detection", exact=True).first.click()
    page.get_by_label("Training fraction").fill("0.2")
    page.get_by_role("button", name="Run anomaly detection").click()
    expect(page.get_by_text(re.compile(r"Analysis #1 finished"))).to_be_visible()
    expect(page.get_by_text("Detected anomaly intervals")).to_be_visible()
    page.screenshot(path=os.path.join(SHOTS, "detection.png"), full_page=True)
    ok("anomaly detection run")

    # 4 dashboard values == backend values
    page.get_by_role("link", name="Dashboard", exact=True).first.click()
    expect(page.get_by_text("Mission Dashboard")).to_be_visible()
    expect(page.locator("[data-testid=stat-card]").first).to_contain_text("2,000")
    stats = json.loads(page.request.get(f"{API}/analyses/1/stats").text())
    cards = page.locator("[data-testid=stat-card] .value")
    page.wait_for_function("document.querySelectorAll('[data-testid=stat-card] .value')[2].innerText !== '…'")
    vals = [cards.nth(i).inner_text() for i in range(4)]
    assert vals[0].replace(",", "") == str(stats["total_records"]), vals
    assert vals[1].replace(",", "") == str(stats["normal_records"]), vals
    assert vals[2].replace(",", "") == str(stats["anomalous_records"]), vals
    assert vals[3] == f"{stats['anomaly_percentage']:.2f}%", vals
    for ch in ["temperature", "voltage", "current", "sensor_reading"]:
        expect(page.locator(f"[data-testid=chart-{ch}] svg.recharts-surface").first).to_be_visible()
    expect(page.locator("[data-testid=score-chart] svg.recharts-surface").first).to_be_visible()
    assert page.locator("[data-testid=heat-cell]").count() == 16
    page.wait_for_timeout(500)
    page.screenshot(path=os.path.join(SHOTS, "dashboard.png"), full_page=True)
    ok(f"dashboard KPIs match backend {vals}; 4 channel charts + score chart + 16 heatmap cells")

    # date filter
    series = json.loads(page.request.get(f"{API}/analyses/1/series?max_points=20000").text())
    mid = series["timestamps"][1000][:16]
    page.get_by_label("Filter start").fill(mid)
    page.wait_for_function("document.querySelectorAll('[data-testid=stat-card] .value')[0].innerText === '1,000'")
    ok("date/time filter changes totals to 1,000 records")
    page.get_by_role("button", name="Clear").click()
    page.wait_for_function("document.querySelectorAll('[data-testid=stat-card] .value')[0].innerText === '2,000'")

    # 5 root cause
    page.get_by_role("link", name="Root-Cause Investigation", exact=True).first.click()
    expect(page.get_by_text("Candidates, not causes.")).to_be_visible()
    expect(page.get_by_role("heading", name=re.compile(r"Anomaly #\d+"))).to_be_visible()
    page.locator("table.data tbody tr.clickable").first.click()
    expect(page.locator(".candidate")).to_contain_text("not a proven cause")
    page.wait_for_timeout(600)
    page.screenshot(path=os.path.join(SHOTS, "rootcause.png"), full_page=True)
    ok("root-cause page with explanation")

    # 6 analytics
    page.get_by_role("link", name="Analytics", exact=True).first.click()
    expect(page.get_by_role("heading", name="Change in correlation")).to_be_visible()
    expect(page.get_by_text("Evaluation against ground truth (synthetic labels)")).to_be_visible()
    page.wait_for_timeout(600)
    page.screenshot(path=os.path.join(SHOTS, "analytics.png"), full_page=True)
    ok("analytics page + evaluation card")

    # 7 reports: downloads
    page.get_by_role("link", name="Reports", exact=True).first.click()
    expect(page.get_by_text("Limitations stated in the report")).to_be_visible()
    with page.expect_download() as d:
        page.get_by_role("button", name="Download PDF report").click()
    path = d.value.path(); data = open(path, "rb").read()
    assert data.startswith(b"%PDF") and len(data) > 2000
    with page.expect_download() as d2:
        page.get_by_role("button", name="Export anomaly intervals (CSV)").click()
    assert "anomaly_id" in open(d2.value.path()).read()
    page.screenshot(path=os.path.join(SHOTS, "reports.png"), full_page=True)
    ok(f"PDF ({len(data)} bytes) and CSV downloads work")

    # 8 settings
    page.get_by_role("link", name="Settings", exact=True).first.click()
    expect(page.get_by_text("Status: ok")).to_be_visible()
    page.get_by_label("Contamination").fill("0.05")
    page.get_by_role("button", name="Save settings").click()
    expect(page.get_by_text("Settings saved.")).to_be_visible()
    assert json.loads(page.request.get(f"{API}/settings").text())["detection"]["contamination"] == 0.05
    page.get_by_label("Contamination").fill("0.02")
    page.get_by_role("button", name="Save settings").click()
    expect(page.get_by_text("Settings saved.")).to_be_visible()
    page.screenshot(path=os.path.join(SHOTS, "settings.png"), full_page=True)
    ok("settings persist through backend")

    # 9 uploads (invalid then valid)
    page.get_by_role("link", name="Telemetry Data", exact=True).first.click()
    open(os.path.join(TMP, "notes.txt"), "w").write("hello")
    page.set_input_files("#up-file", os.path.join(TMP, "notes.txt"))
    expect(page.get_by_text("Only .csv files are supported.")).to_be_visible()
    open(os.path.join(TMP, "nots.csv"), "w").write("a,b\n" + "\n".join(f"{i},{i*2}" for i in range(100)))
    page.set_input_files("#up-file", os.path.join(TMP, "nots.csv"))
    page.get_by_role("button", name="Upload and validate").click()
    expect(page.get_by_role("alert")).to_contain_text("No timestamp column")
    rows = ["timestamp,temp,volt"] + [f"2025-03-01 {i//60:02d}:{i%60:02d}:00,{20+(i%9)*0.3},{28-(i%5)*0.01}" for i in range(300)]
    rows[40] = "2025-03-01 00:40:00,,28.0"; rows[41] = "not-a-date,21,28"
    open(os.path.join(TMP, "good.csv"), "w").write("\n".join(rows))
    page.set_input_files("#up-file", os.path.join(TMP, "good.csv"))
    page.get_by_role("button", name="Upload and validate").click()
    expect(page.get_by_text(re.compile("Uploaded “good”: 299 valid records, 2 channel"))).to_be_visible()
    expect(page.get_by_text("1 row(s) with invalid timestamps were removed.")).to_be_visible()
    page.screenshot(path=os.path.join(SHOTS, "upload.png"), full_page=True)
    ok("invalid CSV rejected with clear messages; valid CSV with defects accepted and reported")

    # run analysis on uploaded (no labels) -> evaluation unavailable
    page.get_by_role("link", name="Anomaly Detection", exact=True).first.click()
    page.get_by_role("button", name="Run anomaly detection").click()
    expect(page.get_by_text(re.compile(r"Analysis #2 finished"))).to_be_visible()
    page.get_by_role("link", name="Analytics", exact=True).first.click()
    expect(page.get_by_text("no ground-truth 'label' column")).to_be_visible()
    ok("uploaded unlabeled dataset analysed; evaluation correctly unavailable")

    # reset with confirmation dialog
    page.get_by_role("link", name="Settings", exact=True).first.click()
    page.get_by_role("button", name="Reset…").click()
    expect(page.get_by_role("dialog")).to_be_visible()
    page.get_by_role("button", name="Cancel").click()
    assert json.loads(page.request.get(f"{API}/health").text())["analyses"] == 2
    page.get_by_role("button", name="Reset…").click()
    page.get_by_role("dialog").get_by_role("button", name="Delete").click()
    expect(page.get_by_text(re.compile("Deleted 2 analysis"))).to_be_visible()
    assert json.loads(page.request.get(f"{API}/health").text())["analyses"] == 0
    ok("reset confirmation dialog: cancel keeps data, confirm deletes")

    # mobile layout
    m = browser.new_context(viewport={"width": 390, "height": 844}); mp = m.new_page()
    mp.goto(BASE); mp.wait_for_timeout(1200)
    mp.get_by_role("button", name="Toggle navigation").click()
    mp.wait_for_timeout(400)
    mp.screenshot(path=os.path.join(SHOTS, "mobile_menu.png"))
    ok("mobile layout renders with collapsible menu")
    browser.close()

print("\nScreenshots in:", SHOTS)
print("\nPROBLEMS:", len(problems))
for pr in problems: print(" -", pr[:300])
sys.exit(1 if problems else 0)
