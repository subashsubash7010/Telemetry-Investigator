# Optional browser end-to-end test

`e2e_browser_test.py` drives the real UI in Chromium (15 steps: empty state, navigation, simulate, preprocess, detection,
dashboard KPIs compared with the API, date filter, root-cause page, analytics, PDF/CSV downloads, settings, invalid/valid CSV upload,
reset dialog, mobile layout) and fails if the browser console shows errors.

1. Start the backend on an empty database and the frontend dev server (see the main README).
2. `pip install playwright` then `python -m playwright install chromium`
3. `python e2e/e2e_browser_test.py`

It has been run on Linux only; the first run of this script is not guaranteed on Windows.
