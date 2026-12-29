import numpy as np
import pandas as pd
import pytest

from app.services.preprocessing import preprocess, validate_csv_bytes, validate_dataframe
from app.services.simulator import CHANNELS, generate_telemetry
from app.utils.errors import ValidationFailed


def _csv(rows: int = 120, **extra) -> bytes:
    ts = pd.date_range("2025-01-01", periods=rows, freq="min")
    df = pd.DataFrame({"timestamp": ts, "temperature": np.linspace(20, 30, rows), "voltage": 28.0})
    for k, v in extra.items():
        df[k] = v
    return df.to_csv(index=False).encode()


def test_valid_csv_accepted():
    df, report = validate_csv_bytes(_csv(), min_rows=50)
    assert report["channels"] == ["temperature", "voltage"]
    assert report["rows_kept"] == 120
    assert not report["has_ground_truth"]


def test_empty_file_rejected():
    with pytest.raises(ValidationFailed):
        validate_csv_bytes(b"", min_rows=50)


def test_garbage_rejected():
    with pytest.raises(ValidationFailed):
        validate_csv_bytes(b"this is not a csv\nat all", min_rows=50)


def test_missing_timestamp_column_rejected():
    raw = pd.DataFrame({"a": range(100), "b": np.arange(100) * 2.0}).to_csv(index=False).encode()
    with pytest.raises(ValidationFailed):
        validate_csv_bytes(raw, min_rows=50)


def test_no_numeric_channels_rejected():
    ts = pd.date_range("2025-01-01", periods=100, freq="min")
    raw = pd.DataFrame({"timestamp": ts, "mode": ["safe"] * 100}).to_csv(index=False).encode()
    with pytest.raises(ValidationFailed):
        validate_csv_bytes(raw, min_rows=50)


def test_too_few_rows_rejected():
    with pytest.raises(ValidationFailed):
        validate_csv_bytes(_csv(rows=10), min_rows=50)


def test_invalid_timestamps_dropped_and_reported():
    ts = list(pd.date_range("2025-01-01", periods=100, freq="min").astype(str))
    ts[5] = "not-a-date"
    raw = pd.DataFrame({"timestamp": ts, "x": np.arange(100.0)}).to_csv(index=False).encode()
    df, report = validate_csv_bytes(raw, min_rows=50)
    assert report["invalid_timestamp_rows"] == 1
    assert len(df) == 99


def test_non_numeric_values_treated_as_missing():
    ts = pd.date_range("2025-01-01", periods=100, freq="min")
    vals = [str(v) for v in np.arange(100.0)]
    vals[10] = "bad"
    raw = pd.DataFrame({"timestamp": ts, "x": vals}).to_csv(index=False).encode()
    df, report = validate_csv_bytes(raw, min_rows=50)
    assert report["non_numeric_values"] == {"x": 1}
    assert df["x"].isna().sum() == 1


def test_ground_truth_columns_detected_and_not_channels():
    sim = generate_telemetry(n_records=300, seed=1)
    df, report = validate_dataframe(sim, min_rows=50)
    assert report["has_ground_truth"]
    assert report["channels"] == CHANNELS
    assert "label" not in report["channels"]


def test_preprocess_removes_duplicates_sorts_and_fills_gaps():
    sim = generate_telemetry(n_records=200, seed=1, anomaly_count=0)[["timestamp", *CHANNELS]]
    sim.loc[20:22, "temperature"] = np.nan  # short gap -> filled
    dup = sim.iloc[[50]]
    shuffled = pd.concat([sim, dup]).sample(frac=1.0, random_state=0).reset_index(drop=True)
    clean, report = preprocess(shuffled, CHANNELS, max_gap=5)
    assert report["duplicate_timestamps_removed"] == 1
    assert clean["timestamp"].is_monotonic_increasing
    assert not clean[CHANNELS].isna().any().any()
    assert report["missing_filled"]["temperature"] == 3
    assert len(clean) == 200


def test_preprocess_drops_rows_with_long_gaps():
    sim = generate_telemetry(n_records=200, seed=1, anomaly_count=0)[["timestamp", *CHANNELS]]
    sim.loc[50:69, "voltage"] = np.nan  # 20-sample gap > max_gap
    clean, report = preprocess(sim, CHANNELS, max_gap=5)
    assert report["rows_dropped_unfillable"] > 0
    assert not clean[CHANNELS].isna().any().any()


def test_preprocess_reports_outliers_without_removing_them():
    sim = generate_telemetry(n_records=200, seed=1, anomaly_count=0)[["timestamp", *CHANNELS]]
    sim.loc[100, "current"] = 50.0
    clean, report = preprocess(sim, CHANNELS)
    assert report["outlier_inspection"]["current"]["iqr_outliers"] >= 1
    assert len(clean) == 200
    assert clean["current"].max() == 50.0


def test_preprocess_scaling_stats_present():
    sim = generate_telemetry(n_records=200, seed=1)[["timestamp", *CHANNELS]]
    _, report = preprocess(sim, CHANNELS)
    for c in CHANNELS:
        assert report["channel_stats"][c]["scaler_scale"] > 0
