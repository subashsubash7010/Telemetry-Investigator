import io
import os

import numpy as np
import pandas as pd

from app.config import settings
from app.services.simulator import generate_telemetry


def simulate(client, n=1500, seed=1, name="Sim"):
    r = client.post("/api/datasets/simulate", json={"name": name, "n_records": n, "seed": seed, "anomaly_count": 4})
    assert r.status_code == 201, r.text
    return r.json()


def analyse(client, dataset_id, **config):
    config.setdefault("train_fraction", 0.2)
    r = client.post("/api/analyses", json={"dataset_id": dataset_id, "config": config})
    assert r.status_code == 201, r.text
    return r.json()


def csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode()


# ------------------------------ health / basics ------------------------------ #
def test_root_and_health(client):
    assert client.get("/").json()["docs"] == "/docs"
    h = client.get("/api/health")
    assert h.status_code == 200
    body = h.json()
    assert body["status"] == "ok" and body["database"] == "ok"
    assert body["datasets"] == 0 and body["analyses"] == 0


def test_swagger_docs_available(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_cors_header_for_allowed_origin(client):
    r = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5173"


# ------------------------------ datasets ------------------------------------- #
def test_simulate_dataset(client):
    ds = simulate(client)
    assert ds["source"] == "simulated"
    assert ds["n_records"] == 1500
    assert ds["channels"] == ["temperature", "voltage", "current", "sensor_reading"]
    assert ds["has_ground_truth"] is True
    assert client.get("/api/datasets").json()[0]["id"] == ds["id"]
    assert client.get(f"/api/datasets/{ds['id']}").json()["name"] == "Sim"


def test_simulate_rejects_invalid_parameters(client):
    r = client.post("/api/datasets/simulate", json={"n_records": 5})
    assert r.status_code == 422
    assert r.json()["error"] == "validation_error"


def test_upload_valid_csv_with_missing_values_and_duplicates(client):
    df = generate_telemetry(n_records=400, seed=2, anomaly_count=0)[["timestamp", "temperature", "voltage"]]
    df.loc[10:12, "temperature"] = np.nan
    df = pd.concat([df, df.iloc[[5]]])
    r = client.post("/api/datasets/upload", files={"file": ("my_data.csv", csv_bytes(df), "text/csv")})
    assert r.status_code == 201, r.text
    ds = r.json()
    assert ds["name"] == "my_data"
    assert ds["channels"] == ["temperature", "voltage"]
    assert ds["has_ground_truth"] is False
    pre = client.post(f"/api/datasets/{ds['id']}/preprocess").json()["report"]
    assert pre["duplicate_timestamps_removed"] == 1
    assert pre["missing_filled"]["temperature"] == 3
    assert pre["rows_output"] == 400


def test_upload_invalid_files_are_rejected_with_clear_messages(client):
    bad_ext = client.post("/api/datasets/upload", files={"file": ("data.txt", b"a,b\n1,2", "text/plain")})
    assert bad_ext.status_code == 422 and "csv" in bad_ext.json()["message"].lower()

    empty = client.post("/api/datasets/upload", files={"file": ("e.csv", b"", "text/csv")})
    assert empty.status_code == 422

    no_time = pd.DataFrame({"a": range(100), "b": np.arange(100) * 1.5})
    r = client.post("/api/datasets/upload", files={"file": ("n.csv", csv_bytes(no_time), "text/csv")})
    assert r.status_code == 422 and "timestamp" in r.json()["message"].lower()

    few = generate_telemetry(n_records=100, seed=1).iloc[:10][["timestamp", "temperature"]]
    r = client.post("/api/datasets/upload", files={"file": ("f.csv", csv_bytes(few), "text/csv")})
    assert r.status_code == 422 and "too few" in r.json()["message"].lower()

    binary = client.post("/api/datasets/upload", files={"file": ("b.csv", bytes(range(256)) * 4, "text/csv")})
    assert binary.status_code == 422
    assert client.get("/api/datasets").json() == []  # nothing was stored


def test_upload_too_large_rejected(client, monkeypatch):
    monkeypatch.setattr(settings, "MAX_UPLOAD_MB", 0)
    r = client.post("/api/datasets/upload", files={"file": ("x.csv", b"timestamp,a\n2025-01-01,1\n", "text/csv")})
    assert r.status_code == 413


def test_dataset_data_pagination_and_filter(client):
    ds = simulate(client, n=500)
    page = client.get(f"/api/datasets/{ds['id']}/data", params={"offset": 10, "limit": 20}).json()
    assert page["total"] == 500 and len(page["rows"]) == 20 and page["offset"] == 10
    assert "temperature" in page["columns"]
    first = page["rows"][0]["timestamp"]
    filt = client.get(f"/api/datasets/{ds['id']}/data", params={"start": first, "limit": 5}).json()
    assert filt["total"] == 490


def test_dataset_not_found(client):
    for url in ("/api/datasets/999", "/api/datasets/999/data"):
        r = client.get(url)
        assert r.status_code == 404 and r.json()["error"] == "not_found"
    assert client.post("/api/datasets/999/preprocess").status_code == 404
    assert client.delete("/api/datasets/999").status_code == 404


# ------------------------------ analyses -------------------------------------- #
def test_full_analysis_flow_and_consistency(client):
    ds = simulate(client)
    a = analyse(client, ds["id"])
    s = a["summary"]
    assert s["n_normal_records"] + s["n_anomalous_records"] == s["n_records"] == 1500
    assert s["n_intervals"] > 0 and s["evaluation_available"] is True

    anomalies = client.get(f"/api/analyses/{a['id']}/anomalies").json()
    assert len(anomalies) == s["n_intervals"]
    assert all(x["top_candidate"] and x["top_candidate"]["channel"] for x in anomalies)

    stats = client.get(f"/api/analyses/{a['id']}/stats").json()
    assert stats["total_records"] == 1500
    assert stats["anomalous_records"] == s["n_anomalous_records"]
    assert sum(stats["severity_counts"].values()) == stats["anomaly_intervals"] == s["n_intervals"]

    inv = client.get(f"/api/analyses/{a['id']}/investigation").json()["investigations"]
    assert len(inv) == len(anomalies)
    one = client.get(f"/api/analyses/{a['id']}/investigation", params={"anomaly_id": anomalies[0]["id"]}).json()
    assert one["investigations"][0]["anomaly_id"] == anomalies[0]["id"]

    an = client.get(f"/api/analyses/{a['id']}/analytics").json()
    assert np.array(an["correlation_all"]["matrix"]).shape == (4, 4)
    assert sum(an["score_histogram"]["counts"]) == 1500


def test_series_downsampling_keeps_anomalous_points_and_time_filter(client):
    ds = simulate(client, n=3000)
    a = analyse(client, ds["id"])
    full = client.get(f"/api/analyses/{a['id']}/series", params={"max_points": 20000}).json()
    small = client.get(f"/api/analyses/{a['id']}/series", params={"max_points": 300}).json()
    assert full["returned"] == 3000
    assert small["returned"] < full["returned"]
    assert sum(small["is_anomaly"]) == sum(full["is_anomaly"])  # all flagged points survive downsampling
    assert set(full["channels"]) == {"temperature", "voltage", "current", "sensor_reading"}

    mid = full["timestamps"][1500]
    part = client.get(f"/api/analyses/{a['id']}/series", params={"start": mid, "max_points": 20000}).json()
    assert part["total_in_range"] == 1500
    st = client.get(f"/api/analyses/{a['id']}/stats", params={"start": mid}).json()
    assert st["total_records"] == 1500


def test_evaluation_for_simulated_and_unavailable_for_unlabelled_upload(client):
    ds = simulate(client)
    a = analyse(client, ds["id"])
    ev = client.get(f"/api/analyses/{a['id']}/evaluation").json()
    assert ev["available"] is True
    assert 0.0 <= ev["detection"]["point_level"]["f1"] <= 1.0
    assert ev["detection"]["training_records_excluded"] == a["summary"]["n_train"]
    assert ev["ranking"]["events_evaluated"] >= 1

    df = generate_telemetry(n_records=600, seed=3)[["timestamp", "temperature", "voltage", "current"]]
    up = client.post("/api/datasets/upload", files={"file": ("u.csv", csv_bytes(df), "text/csv")}).json()
    a2 = analyse(client, up["id"], train_fraction=1.0)
    ev2 = client.get(f"/api/analyses/{a2['id']}/evaluation").json()
    assert ev2["available"] is False


def test_analysis_validation_and_errors(client):
    ds = simulate(client, n=500)
    assert client.post("/api/analyses", json={"dataset_id": 999}).status_code == 404
    assert client.post("/api/analyses", json={"dataset_id": ds["id"], "config": {"contamination": 0.9}}).status_code == 422
    r = client.post("/api/analyses", json={"dataset_id": ds["id"], "config": {"channels": ["nope"]}})
    assert r.status_code == 422 and "Unknown channel" in r.json()["message"]
    for path in ("", "/anomalies", "/series", "/stats", "/investigation", "/analytics", "/evaluation"):
        assert client.get(f"/api/analyses/999{path}").status_code == 404


def test_channel_subset_analysis(client):
    ds = simulate(client)
    a = analyse(client, ds["id"], channels=["temperature", "current"])
    assert a["summary"]["channels"] == ["temperature", "current"]
    s = client.get(f"/api/analyses/{a['id']}/series").json()
    assert set(s["channels"]) == {"temperature", "current"}


def test_delete_analysis_and_dataset_cascade(client):
    ds = simulate(client, n=600)
    a = analyse(client, ds["id"])
    points = settings.analyses_dir / f"{a['id']}_points.csv"
    assert points.exists()
    assert client.delete(f"/api/analyses/{a['id']}").status_code == 204
    assert not points.exists()
    assert client.get(f"/api/analyses/{a['id']}").status_code == 404

    a2 = analyse(client, ds["id"])
    assert client.delete(f"/api/datasets/{ds['id']}").status_code == 204
    assert client.get(f"/api/analyses/{a2['id']}").status_code == 404
    assert not (settings.datasets_dir / f"{ds['id']}_raw.csv").exists()


# ------------------------------ reports --------------------------------------- #
def test_reports_pdf_and_csv_exports(client):
    ds = simulate(client)
    a = analyse(client, ds["id"])
    pdf = client.get(f"/api/reports/{a['id']}/pdf")
    assert pdf.status_code == 200 and pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF") and len(pdf.content) > 2000
    assert "attachment" in pdf.headers["content-disposition"]

    csv1 = client.get(f"/api/reports/{a['id']}/anomalies.csv")
    t1 = pd.read_csv(io.StringIO(csv1.text))
    assert len(t1) == a["summary"]["n_intervals"]
    assert {"start_time", "severity", "top_candidate_channel"} <= set(t1.columns)

    csv2 = client.get(f"/api/reports/{a['id']}/records.csv")
    t2 = pd.read_csv(io.StringIO(csv2.text))
    assert len(t2) == a["summary"]["n_anomalous_records"]
    assert "label" not in t2.columns  # ground truth is never exported as a result

    summary = client.get(f"/api/reports/{a['id']}/summary").json()
    assert summary["limitations"] and summary["analysis"]["config"]["contamination"] == 0.02
    assert client.get("/api/reports/999/pdf").status_code == 404


# ------------------------------ settings / reset ------------------------------ #
def test_settings_roundtrip_and_validation(client):
    s = client.get("/api/settings").json()
    assert s["detection"]["contamination"] == 0.02
    s["detection"]["contamination"] = 0.05
    s["max_gap_samples"] = 8
    assert client.put("/api/settings", json=s).status_code == 200
    again = client.get("/api/settings").json()
    assert again["detection"]["contamination"] == 0.05 and again["max_gap_samples"] == 8
    s["detection"]["contamination"] = 5
    assert client.put("/api/settings", json=s).status_code == 422


def test_reset_requires_confirmation_and_scopes(client):
    ds = simulate(client, n=600)
    analyse(client, ds["id"])
    assert client.post("/api/reset", json={"scope": "analyses"}).status_code == 422
    assert client.post("/api/reset", json={"scope": "bogus", "confirm": True}).status_code == 422
    r = client.post("/api/reset", json={"scope": "analyses", "confirm": True}).json()
    assert r == {"analyses_deleted": 1, "datasets_deleted": 0}
    assert len(client.get("/api/datasets").json()) == 1
    r = client.post("/api/reset", json={"scope": "all", "confirm": True}).json()
    assert r["datasets_deleted"] == 1
    assert client.get("/api/datasets").json() == []
    assert not any(settings.datasets_dir.glob("*.csv"))
