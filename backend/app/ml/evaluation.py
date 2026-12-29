"""Evaluation against ground-truth labels (only possible when the dataset has a `label` column,
e.g. the labelled SIMULATED data). Never applicable to real data without labels."""
from __future__ import annotations

import numpy as np

from .intervals import find_intervals


def _safe_div(a: float, b: float) -> float:
    return float(a / b) if b else 0.0


def point_metrics(truth: np.ndarray, pred: np.ndarray) -> dict:
    truth = truth.astype(bool)
    pred = pred.astype(bool)
    tp = int((truth & pred).sum())
    fp = int((~truth & pred).sum())
    fn = int((truth & ~pred).sum())
    tn = int((~truth & ~pred).sum())
    precision = _safe_div(tp, tp + fp)
    recall = _safe_div(tp, tp + fn)
    f1 = _safe_div(2 * precision * recall, precision + recall)
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "false_positive_rate": _safe_div(fp, fp + tn),
    }


def _overlaps(a: tuple[int, int], b: tuple[int, int]) -> bool:
    return a[0] <= b[1] and b[0] <= a[1]


def event_metrics(truth: np.ndarray, detected: list[tuple[int, int]]) -> dict:
    true_events = find_intervals(truth.astype(bool), merge_gap=0, min_length=1)
    hit_true = sum(any(_overlaps(t, d) for d in detected) for t in true_events)
    hit_det = sum(any(_overlaps(d, t) for t in true_events) for d in detected)
    return {
        "true_events": len(true_events),
        "detected_events": len(detected),
        "true_events_detected": int(hit_true),
        "detected_events_matching_truth": int(hit_det),
        "event_recall": _safe_div(hit_true, len(true_events)),
        "event_precision": _safe_div(hit_det, len(detected)),
    }


def evaluate_detection(truth: np.ndarray, flags: np.ndarray, intervals: list[tuple[int, int]], n_train: int) -> dict:
    """Metrics on the held-out part (indices >= n_train). Intervals are clipped to that part."""
    t, p = truth[n_train:], flags[n_train:]
    held = [(max(s, n_train) - n_train, e - n_train) for s, e in intervals if e >= n_train]
    return {
        "evaluated_records": int(len(t)),
        "training_records_excluded": int(n_train),
        "point_level": point_metrics(t, p),
        "event_level": event_metrics(t, held),
    }
