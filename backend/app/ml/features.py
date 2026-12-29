"""Feature engineering for time-series anomaly detection."""
from __future__ import annotations

import numpy as np
import pandas as pd

SUFFIXES = ("z", "diff", "rstd")


def feature_names(channels: list[str]) -> list[str]:
    return [f"{c}__{s}" for c in channels for s in SUFFIXES]


def channel_of(feature: str) -> str:
    return feature.rsplit("__", 1)[0]


def build_features(scaled: np.ndarray, channels: list[str], window: int) -> pd.DataFrame:
    """Per channel: standardised value (z), first difference of z, and rolling std of z.

    The difference and rolling-std features give the (otherwise point-wise) Isolation Forest
    some temporal context: sudden jumps and unusual local variability become visible.
    """
    frame = pd.DataFrame(scaled, columns=channels)
    parts = {}
    for c in channels:
        z = frame[c]
        parts[f"{c}__z"] = z
        parts[f"{c}__diff"] = z.diff().fillna(0.0)
        parts[f"{c}__rstd"] = z.rolling(window, min_periods=1).std(ddof=0).fillna(0.0)
    return pd.DataFrame(parts)[feature_names(channels)]
