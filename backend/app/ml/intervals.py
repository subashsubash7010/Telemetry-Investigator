"""Turn per-record anomaly flags into anomaly intervals with a severity rating."""
from __future__ import annotations

import numpy as np

SEVERITY_BANDS = [(0.25, "Low"), (0.50, "Medium"), (0.75, "High"), (1.01, "Critical")]


def find_intervals(flags: np.ndarray, merge_gap: int = 3, min_length: int = 2) -> list[tuple[int, int]]:
    """Return inclusive (start, end) index pairs of merged anomalous runs."""
    idx = np.flatnonzero(flags)
    if idx.size == 0:
        return []
    runs: list[list[int]] = []
    start = prev = int(idx[0])
    for i in idx[1:]:
        i = int(i)
        if i - prev - 1 <= merge_gap:
            prev = i
        else:
            runs.append([start, prev])
            start = prev = i
    runs.append([start, prev])
    return [(s, e) for s, e in runs if (e - s + 1) >= min_length]


def severity_index(peak: float, threshold: float, max_score: float) -> float:
    """Relative severity in [0, 1]: how far the peak exceeds the threshold, scaled by the
    largest score seen in the same dataset. This is a RELATIVE indicator, not a physical severity."""
    denom = max_score - threshold
    if denom <= 0:
        return 0.0
    return float(np.clip((peak - threshold) / denom, 0.0, 1.0))


def severity_label(index: float) -> str:
    for upper, label in SEVERITY_BANDS:
        if index < upper:
            return label
    return "Critical"
