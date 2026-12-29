import numpy as np
import pytest

from app.ml.detector import run_detection
from app.ml.evaluation import evaluate_detection, event_metrics, point_metrics
from app.ml.intervals import find_intervals, severity_index, severity_label
from app.schemas.config import DetectionConfig
from app.services.simulator import CHANNELS, generate_telemetry


def _run(seed=1, **cfg):
    df = generate_telemetry(n_records=2000, seed=seed, anomaly_count=4)
    config = DetectionConfig(train_fraction=0.2, **cfg)
    return df, run_detection(df, CHANNELS, config)


def test_find_intervals_merges_gaps_and_filters_short_runs():
    flags = np.zeros(50, dtype=bool)
    flags[[5, 6, 9, 10, 30]] = True
    assert find_intervals(flags, merge_gap=2, min_length=1) == [(5, 10), (30, 30)]
    assert find_intervals(flags, merge_gap=2, min_length=2) == [(5, 10)]
    assert find_intervals(flags, merge_gap=0, min_length=1) == [(5, 6), (9, 10), (30, 30)]
    assert find_intervals(np.zeros(10, dtype=bool)) == []


def test_severity_mapping():
    assert severity_index(0.5, 0.5, 1.0) == 0.0
    assert severity_index(1.0, 0.5, 1.0) == 1.0
    assert severity_index(0.7, 0.8, 0.8) == 0.0  # degenerate range
    assert [severity_label(x) for x in (0.1, 0.3, 0.6, 0.9)] == ["Low", "Medium", "High", "Critical"]


def test_detector_outputs_have_expected_shape_and_types():
    df, r = _run()
    assert r.scores.shape == (len(df),)
    assert r.flags.dtype == bool
    assert r.threshold > 0
    assert r.n_train == int(round(0.2 * len(df)))
    assert all(i["start_index"] <= i["end_index"] for i in r.intervals)
    assert all(i["severity"] in {"Low", "Medium", "High", "Critical"} for i in r.intervals)


def test_scaler_is_fitted_on_training_portion_only():
    df, r = _run()
    expected = df[CHANNELS].to_numpy()[: r.n_train].mean(axis=0)
    assert np.allclose(r.scaler.mean_, expected)


def test_detection_is_reproducible():
    df = generate_telemetry(n_records=800, seed=9)
    cfg = DetectionConfig()
    a = run_detection(df, CHANNELS, cfg)
    b = run_detection(df, CHANNELS, cfg)
    assert np.allclose(a.scores, b.scores)
    assert (a.flags == b.flags).all()


def test_higher_contamination_flags_more_records():
    df = generate_telemetry(n_records=1500, seed=4)
    low = run_detection(df, CHANNELS, DetectionConfig(contamination=0.01))
    high = run_detection(df, CHANNELS, DetectionConfig(contamination=0.10))
    assert high.flags.sum() > low.flags.sum()


def test_too_short_input_rejected():
    df = generate_telemetry(n_records=100, seed=1).iloc[:10]
    with pytest.raises(ValueError):
        run_detection(df, CHANNELS, DetectionConfig())


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_labelled_synthetic_evaluation_on_held_out_data(seed):
    """Model is fitted on the first 20% (nominal by construction) and evaluated on the remaining 80%."""
    df, r = _run(seed=seed)
    truth = df["label"].to_numpy()
    assert truth[: r.n_train].sum() == 0  # training part contains no injected faults
    ev = evaluate_detection(truth, r.flags, [(i["start_index"], i["end_index"]) for i in r.intervals], r.n_train)
    assert ev["evaluated_records"] == len(df) - r.n_train
    # conservative sanity bounds observed on labelled synthetic data (not a claim for real telemetry)
    assert ev["event_level"]["event_recall"] >= 0.75
    assert ev["point_level"]["false_positive_rate"] < 0.10
    assert ev["point_level"]["recall"] > 0.3


def test_metric_functions_on_known_values():
    truth = np.array([1, 1, 0, 0, 1, 0])
    pred = np.array([1, 0, 0, 1, 1, 0])
    m = point_metrics(truth, pred)
    assert (m["tp"], m["fp"], m["fn"], m["tn"]) == (2, 1, 1, 2)
    assert m["precision"] == pytest.approx(2 / 3)
    assert m["recall"] == pytest.approx(2 / 3)
    assert m["false_positive_rate"] == pytest.approx(1 / 3)
    e = event_metrics(np.array([0, 1, 1, 0, 0, 1, 0]), [(1, 1), (4, 4)])
    assert e["true_events"] == 2 and e["true_events_detected"] == 1
    assert e["detected_events_matching_truth"] == 1
