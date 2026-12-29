import numpy as np
import pytest

from app.services.simulator import CHANNELS, generate_telemetry


def test_generation_shape_and_columns():
    df = generate_telemetry(n_records=1000, seed=1)
    assert len(df) == 1000
    for col in ["timestamp", *CHANNELS, "label", "fault_channel", "anomaly_type"]:
        assert col in df.columns
    assert df["timestamp"].is_monotonic_increasing
    assert not df[CHANNELS].isna().any().any()


def test_reproducible_with_same_seed():
    a = generate_telemetry(n_records=500, seed=7)
    b = generate_telemetry(n_records=500, seed=7)
    assert np.allclose(a[CHANNELS].to_numpy(), b[CHANNELS].to_numpy())
    assert (a["label"] == b["label"]).all()


def test_different_seed_changes_data():
    a = generate_telemetry(n_records=500, seed=1)
    b = generate_telemetry(n_records=500, seed=2)
    assert not np.allclose(a["temperature"], b["temperature"])


def test_injected_anomalies_are_labelled_and_after_warmup():
    df = generate_telemetry(n_records=2000, seed=3, anomaly_count=4)
    assert df["label"].sum() > 0
    assert df.loc[: int(0.2 * len(df)) - 1, "label"].sum() == 0
    flagged = df[df["label"] == 1]
    assert (flagged["fault_channel"] != "").all()
    assert set(flagged["fault_channel"]).issubset(set(CHANNELS))


def test_zero_anomalies():
    df = generate_telemetry(n_records=300, anomaly_count=0)
    assert df["label"].sum() == 0


def test_too_few_records_rejected():
    with pytest.raises(ValueError):
        generate_telemetry(n_records=10)


def test_values_in_plausible_ranges():
    df = generate_telemetry(n_records=2000, seed=5, anomaly_count=0)
    assert 15 < df["temperature"].mean() < 35
    assert 26 < df["voltage"].mean() < 29
    assert 2 < df["current"].mean() < 6
