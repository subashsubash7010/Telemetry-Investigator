"""Multivariate analysis: channel relationships and normal-vs-anomalous comparison."""
from __future__ import annotations

import numpy as np
import pandas as pd


def interval_mask(n: int, intervals: list[tuple[int, int]], pad: int = 0) -> np.ndarray:
    mask = np.zeros(n, dtype=bool)
    for s, e in intervals:
        mask[max(0, s - pad) : min(n, e + pad + 1)] = True
    return mask


def _corr(frame: pd.DataFrame) -> np.ndarray | None:
    if len(frame) < 10:
        return None
    with np.errstate(invalid="ignore", divide="ignore"):
        c = frame.corr(method="pearson").to_numpy()
    return np.nan_to_num(c, nan=0.0)


def analyze(df: pd.DataFrame, channels: list[str], intervals: list[tuple[int, int]], pad: int = 5) -> dict:
    n = len(df)
    in_interval = interval_mask(n, intervals)
    normal_mask = ~interval_mask(n, intervals, pad=pad)
    normal = df.loc[normal_mask, channels]
    anomalous = df.loc[in_interval, channels]

    corr_all = _corr(df[channels])
    corr_norm = _corr(normal)
    corr_anom = _corr(anomalous)
    delta = (corr_anom - corr_norm) if (corr_anom is not None and corr_norm is not None) else None

    comparison = []
    nstd = normal.std(ddof=0)
    for c in channels:
        ns = float(nstd[c]) if len(normal) else 0.0
        am = float(anomalous[c].mean()) if len(anomalous) else None
        nm = float(normal[c].mean()) if len(normal) else None
        std_diff = ((am - nm) / ns) if (am is not None and nm is not None and ns > 0) else None
        comparison.append(
            {
                "channel": c,
                "normal_mean": nm,
                "normal_std": ns if len(normal) else None,
                "anomalous_mean": am,
                "anomalous_std": float(anomalous[c].std(ddof=0)) if len(anomalous) else None,
                "standardised_difference": std_diff,
            }
        )

    pair_changes = []
    if delta is not None:
        for i in range(len(channels)):
            for j in range(i + 1, len(channels)):
                pair_changes.append(
                    {
                        "channel_a": channels[i],
                        "channel_b": channels[j],
                        "normal_correlation": float(corr_norm[i, j]),
                        "anomalous_correlation": float(corr_anom[i, j]),
                        "change": float(delta[i, j]),
                    }
                )
        pair_changes.sort(key=lambda r: abs(r["change"]), reverse=True)

    # Mahalanobis distance of each anomalous interval's mean vector from the normal distribution
    unusual = []
    if len(normal) > len(channels) + 2 and intervals:
        mu = normal.mean().to_numpy()
        cov = np.cov(normal.to_numpy(), rowvar=False).reshape(len(channels), len(channels))
        cov = cov + 1e-9 * np.eye(len(channels))
        inv = np.linalg.pinv(cov)
        for k, (s, e) in enumerate(intervals):
            vec = df.loc[s:e, channels].mean().to_numpy()
            d = float(np.sqrt(max(0.0, (vec - mu) @ inv @ (vec - mu))))
            unusual.append({"interval_index": k, "start_index": s, "end_index": e, "mahalanobis_distance": d})
        unusual.sort(key=lambda r: r["mahalanobis_distance"], reverse=True)

    def pack(m):
        return None if m is None else {"channels": channels, "matrix": m.tolist()}

    return {
        "channels": channels,
        "n_normal_records": int(normal_mask.sum()),
        "n_anomalous_records": int(in_interval.sum()),
        "correlation_all": pack(corr_all),
        "correlation_normal": pack(corr_norm),
        "correlation_anomalous": pack(corr_anom),
        "correlation_change": pack(delta),
        "channel_comparison": comparison,
        "pair_changes": pair_changes,
        "unusual_combinations": unusual,
        "note": (
            "Correlations describe statistical association within this dataset. "
            "A change in correlation does not prove a physical cause."
        ),
    }
