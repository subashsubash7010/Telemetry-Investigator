import numpy as np
import pandas as pd
import pytest

from app.ml.detector import run_detection
from app.ml.multivariate import analyze, interval_mask
from app.ml.rootcause import investigate
from app.schemas.config import DetectionConfig
from app.services.simulator import CHANNELS, generate_telemetry


def _controlled_frame(n=1200, seed=0):
    """Independent noisy channels; only `beta` shifts strongly inside one known interval."""
    rng = np.random.default_rng(seed)
    df = pd.DataFrame(
        {
            "timestamp": pd.date_range("2025-01-01", periods=n, freq="min"),
            "alpha": rng.normal(10, 1, n),
            "beta": rng.normal(50, 2, n),
            "gamma": rng.normal(-5, 0.5, n),
        }
    )
    df.loc[800:830, "beta"] += 25  # large shift in beta only
    return df, ["alpha", "beta", "gamma"]


def test_controlled_shift_ranks_shifted_channel_first():
    df, ch = _controlled_frame()
    res = run_detection(df, ch, DetectionConfig(contamination=0.03, train_fraction=0.5))
    inv = investigate(df, ch, res, 5)
    target = [a for a in inv if a["start_index"] <= 830 and a["end_index"] >= 800]
    assert target, "the injected interval should be detected"
    top = target[0]["candidates"][0]
    assert top["channel"] == "beta"
    assert top["direction"] == "increase"
    assert top["deviation_sigma"] > 5


def test_candidate_structure_and_bounds():
    df = generate_telemetry(n_records=1500, seed=2)
    res = run_detection(df, CHANNELS, DetectionConfig(train_fraction=0.2))
    inv = investigate(df, CHANNELS, res, 5)
    assert len(inv) == len(res.intervals) > 0
    for a in inv:
        cands = a["candidates"]
        assert [c["rank"] for c in cands] == list(range(1, len(CHANNELS) + 1))
        scores = [c["evidence_score"] for c in cands]
        assert scores == sorted(scores, reverse=True)
        assert all(0.0 <= s <= 1.0 for s in scores)
        assert all(0.0 <= c["score_drop_fraction"] <= 1.0 for c in cands)
        assert all("not a proven cause" in c["explanation"] for c in cands)
        assert "not proven physical root causes" in a["method"]["caveat"]


def test_no_intervals_returns_empty_list():
    df = generate_telemetry(n_records=400, seed=1, anomaly_count=0)
    res = run_detection(df, CHANNELS, DetectionConfig(contamination=0.01, min_interval_length=1000))
    assert investigate(df, CHANNELS, res, 5) == []


def test_onset_lead_detected_when_channel_deviates_before_interval():
    rng = np.random.default_rng(3)
    n = 1200
    df = pd.DataFrame(
        {
            "timestamp": pd.date_range("2025-01-01", periods=n, freq="min"),
            "early": rng.normal(0, 1, n),
            "late": rng.normal(0, 1, n),
        }
    )
    df.loc[700:709, "early"] += 12  # starts 10 samples before the main event
    df.loc[710:740, "early"] += 12
    df.loc[710:740, "late"] += 12
    res = run_detection(df, ["early", "late"], DetectionConfig(contamination=0.03, train_fraction=0.5, merge_gap=0))
    inv = investigate(df, ["early", "late"], res, 5)
    ev = [a for a in inv if a["start_index"] <= 740 and a["end_index"] >= 710]
    assert ev
    cand = {c["channel"]: c for c in ev[0]["candidates"]}
    assert cand["early"]["onset_lead_samples"] is not None
    assert cand["early"]["onset_lead_samples"] >= (cand["late"]["onset_lead_samples"] or 0)


def test_hit_rates_on_labelled_synthetic_faults():
    """Observed on simulated data only: the injected primary channel is usually among the top candidates."""
    hits1 = hits3 = total = 0
    for seed in (1, 2, 3):
        df = generate_telemetry(n_records=2000, seed=seed, anomaly_count=4)
        res = run_detection(df, CHANNELS, DetectionConfig(train_fraction=0.2))
        for a in investigate(df, CHANNELS, res, 5):
            seg = df.iloc[a["start_index"] : a["end_index"] + 1]
            truth = seg[seg["label"] == 1]
            if truth.empty:
                continue
            fault = truth["fault_channel"].mode().iloc[0]
            names = [c["channel"] for c in a["candidates"]]
            total += 1
            hits1 += names[0] == fault
            hits3 += fault in names[:3]
    assert total >= 6
    assert hits3 / total >= 0.8
    assert hits1 / total >= 0.5


def test_multivariate_correlation_properties():
    df = generate_telemetry(n_records=1500, seed=4)
    res = run_detection(df, CHANNELS, DetectionConfig(train_fraction=0.2))
    intervals = [(i["start_index"], i["end_index"]) for i in res.intervals]
    m = analyze(df, CHANNELS, intervals)
    mat = np.array(m["correlation_all"]["matrix"])
    assert mat.shape == (4, 4)
    assert np.allclose(mat, mat.T)
    assert np.allclose(np.diag(mat), 1.0)
    assert m["n_anomalous_records"] == int(interval_mask(len(df), intervals).sum())
    assert len(m["channel_comparison"]) == 4
    dists = [u["mahalanobis_distance"] for u in m["unusual_combinations"]]
    assert dists == sorted(dists, reverse=True)
    changes = [abs(p["change"]) for p in m["pair_changes"]]
    assert changes == sorted(changes, reverse=True)
    assert "does not prove" in m["note"]


def test_multivariate_without_intervals():
    df = generate_telemetry(n_records=300, seed=1, anomaly_count=0)
    m = analyze(df, CHANNELS, [])
    assert m["correlation_anomalous"] is None
    assert m["unusual_combinations"] == []
