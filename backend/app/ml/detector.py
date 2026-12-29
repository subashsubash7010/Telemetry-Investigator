"""Isolation Forest anomaly detector for multivariate telemetry."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from ..schemas.config import DetectionConfig
from .features import build_features
from .intervals import find_intervals, severity_index, severity_label


@dataclass
class DetectionResult:
    channels: list[str]
    scaler: StandardScaler
    model: IsolationForest
    features: pd.DataFrame
    scores: np.ndarray  # higher = more anomalous
    flags: np.ndarray  # bool per record
    threshold: float
    n_train: int
    intervals: list[dict]


def run_detection(df: pd.DataFrame, channels: list[str], config: DetectionConfig) -> DetectionResult:
    """Fit an Isolation Forest on the leading `train_fraction` of the data and score every record.

    * The scaler and the forest are fitted on the training portion only.
    * Scores are `-score_samples` (higher = more anomalous).
    * The decision threshold is the (1 - contamination) quantile of the TRAINING scores.
    """
    if len(df) < 20:
        raise ValueError("At least 20 records are required for detection.")
    n = len(df)
    n_train = max(10, int(round(n * config.train_fraction)))
    values = df[channels].to_numpy(dtype=float)

    scaler = StandardScaler().fit(values[:n_train])
    scaled = scaler.transform(values)
    feats = build_features(scaled, channels, config.window_size)

    model = IsolationForest(
        n_estimators=config.n_estimators,
        contamination=config.contamination,
        random_state=config.random_state,
        n_jobs=1,
    )
    model.fit(feats.iloc[:n_train].to_numpy())
    scores = -model.score_samples(feats.to_numpy())
    threshold = float(np.quantile(scores[:n_train], 1.0 - config.contamination))
    flags = scores > threshold

    max_score = float(scores.max())
    intervals = []
    for s, e in find_intervals(flags, config.merge_gap, config.min_interval_length):
        seg = scores[s : e + 1]
        peak = float(seg.max())
        sev = severity_index(peak, threshold, max_score)
        intervals.append(
            {
                "start_index": int(s),
                "end_index": int(e),
                "n_points": int(e - s + 1),
                "n_flagged": int(flags[s : e + 1].sum()),
                "peak_score": peak,
                "mean_score": float(seg.mean()),
                "severity_index": sev,
                "severity": severity_label(sev),
            }
        )
    return DetectionResult(channels, scaler, model, feats, scores, flags, threshold, n_train, intervals)
