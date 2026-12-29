"""Synthetic spacecraft telemetry generator.

The data are SIMULATED. They mimic an orbit-driven thermal/power cycle and contain
labelled injected faults so detection and ranking can be evaluated against a known
ground truth. They are not real spacecraft measurements.
"""
from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import pandas as pd

CHANNELS = ["temperature", "voltage", "current", "sensor_reading"]
ANOMALY_TYPES = ["thermal_drift", "voltage_sag", "current_surge", "sensor_fault"]
TYPE_TO_CHANNEL = {
    "thermal_drift": "temperature",
    "voltage_sag": "voltage",
    "current_surge": "current",
    "sensor_fault": "sensor_reading",
}


def _window(length: int) -> np.ndarray:
    """Trapezoid profile: ramp up, hold, ramp down (values 0..1)."""
    ramp = max(2, length // 5)
    w = np.ones(length)
    w[:ramp] = np.linspace(0.0, 1.0, ramp)
    w[-ramp:] = np.linspace(1.0, 0.0, ramp)
    return w


def generate_telemetry(
    n_records: int = 2000,
    interval_seconds: int = 60,
    seed: int = 42,
    anomaly_count: int = 4,
    noise_level: float = 1.0,
    start: datetime | None = None,
) -> pd.DataFrame:
    """Return a DataFrame with timestamp, four channels and ground-truth columns."""
    if n_records < 100:
        raise ValueError("n_records must be at least 100")
    rng = np.random.default_rng(seed)
    start = start or datetime(2025, 1, 1, 0, 0, 0)
    idx = np.arange(n_records)

    period = max(30.0, 5400.0 / interval_seconds)  # ~90-minute orbit
    phase = 2.0 * np.pi * idx / period
    sun_raw = np.clip((np.sin(phase) + 0.35) / 1.35, 0.0, 1.0)
    sun = pd.Series(sun_raw).ewm(alpha=0.15).mean().to_numpy()  # thermal lag
    duty = ((idx // max(1, int(period // 3))) % 2 == 0).astype(float)  # payload duty cycle

    n = noise_level
    temperature = 20.0 + 10.0 * sun + rng.normal(0, 0.35 * n, n_records)
    voltage = 28.4 - 1.0 * (1.0 - sun) + rng.normal(0, 0.04 * n, n_records)
    current = 3.2 + 1.0 * sun + 0.6 * duty + rng.normal(0, 0.08 * n, n_records)
    sensor = (
        100.0 + 0.5 * (temperature - 20.0) + 2.5 * np.sin(2.0 * phase) + rng.normal(0, 0.3 * n, n_records)
    )

    label = np.zeros(n_records, dtype=int)
    fault_channel = np.array([""] * n_records, dtype=object)
    anomaly_type = np.array([""] * n_records, dtype=object)

    # place non-overlapping anomalies after the first 20% so early data stay nominal
    placed: list[tuple[int, int, str]] = []
    types = [ANOMALY_TYPES[i % len(ANOMALY_TYPES)] for i in range(anomaly_count)]
    rng.shuffle(types)
    lo, hi = int(0.2 * n_records), n_records - 60
    for kind in types:
        for _ in range(200):
            length = int(rng.integers(12, max(14, min(40, n_records // 20))))
            s = int(rng.integers(lo, max(lo + 1, hi)))
            e = s + length
            if e >= n_records - 5:
                continue
            if all(e + 80 < ps or s > pe + 80 for ps, pe, _ in placed):
                placed.append((s, e, kind))
                break
    placed.sort()

    for s, e, kind in placed:
        L = e - s
        w = _window(L)
        sl = slice(s, e)
        if kind == "thermal_drift":
            temperature[sl] += 12.0 * w
            current[sl] += 1.4 * w
            voltage[sl] -= 0.5 * w
        elif kind == "voltage_sag":
            voltage[sl] -= 2.6 * w
            current[sl] += 0.9 * w
        elif kind == "current_surge":
            current[sl] += 3.0 * w + rng.normal(0, 0.15 * n, L)
        elif kind == "sensor_fault":
            sensor[sl] += 9.0 * w + rng.normal(0, 1.5 * n, L)
        label[sl] = 1
        fault_channel[sl] = TYPE_TO_CHANNEL[kind]
        anomaly_type[sl] = kind

    timestamps = [start + timedelta(seconds=int(i) * interval_seconds) for i in idx]
    return pd.DataFrame(
        {
            "timestamp": timestamps,
            "temperature": temperature,
            "voltage": voltage,
            "current": current,
            "sensor_reading": sensor,
            "label": label,
            "fault_channel": fault_channel,
            "anomaly_type": anomaly_type,
        }
    )
