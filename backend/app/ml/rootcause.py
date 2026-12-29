"""Root-cause CANDIDATE investigation.

For each detected anomaly interval, telemetry channels are ranked by how strongly they are
associated with the anomaly. This is a statistical ranking only: it does NOT identify the
physical cause of a fault.

Evidence collected per channel
------------------------------
* deviation_sigma  - mean value during the interval vs. a robust baseline (median / 1.4826*MAD of
                     normal records), in baseline standard deviations.
* peak_sigma       - largest signed deviation inside the interval, same units.
* before/during/after means - to see when the channel changed and whether it returned to normal.
* onset_lead_samples - how many samples before the interval start the channel first deviated
                     (|robust z| > 3 for two consecutive samples); None if it never did.
* score_drop_fraction - ablation: the fraction of the interval's excess anomaly score (over the
                     typical normal score) that disappears when this channel's features are replaced
                     by their normal (median) values. Values are not additive across channels.

Evidence score (0..1)
---------------------
evidence_score = 0.5 * |deviation_sigma| / max_c |deviation_sigma|
               + 0.5 * score_drop_fraction / max_c score_drop_fraction
(max over the channels of the SAME anomaly). It is a relative ranking index inside one anomaly.
It is NOT a probability, a confidence level or a measure of causation.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .detector import DetectionResult
from .features import SUFFIXES
from .multivariate import interval_mask

KAPPA = 3.0
METHOD = {
    "evidence_score": "0.5*normalised |deviation| + 0.5*normalised score-drop fraction (relative index within one anomaly)",
    "baseline": "median and 1.4826*MAD of records outside all anomaly intervals (padded)",
    "onset_rule": f"first sample with |robust z| > {KAPPA} for two consecutive samples before/inside the interval",
    "caveat": (
        "Candidates are statistical associations with the detected anomaly, not proven physical root causes. "
        "Correlation and temporal precedence do not establish causation."
    ),
}


def _robust_baseline(values: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    med = np.median(values, axis=0)
    mad = np.median(np.abs(values - med), axis=0) * 1.4826
    std = values.std(axis=0)
    spread = np.where(mad > 0, mad, std)
    spread = np.where(spread > 0, spread, 1e-9 + 1e-9 * np.abs(med))
    return med, spread


def _onset(z: np.ndarray, lo: int, s: int, e: int) -> int | None:
    """Earliest index in [lo, e] with |z| > KAPPA on two consecutive samples (one if the window is 1 long)."""
    hi = e
    for t in range(lo, hi + 1):
        if abs(z[t]) > KAPPA and (t == hi or abs(z[t + 1]) > KAPPA):
            return t
    return None


def investigate(df: pd.DataFrame, channels: list[str], result: DetectionResult, window_size: int) -> list[dict]:
    n = len(df)
    values = df[channels].to_numpy(dtype=float)
    intervals = [(i["start_index"], i["end_index"]) for i in result.intervals]
    if not intervals:
        return []

    pad = max(window_size, 10)
    base_mask = ~interval_mask(n, intervals, pad=pad)
    if base_mask.sum() < 20:
        base_mask = ~interval_mask(n, intervals)
    if base_mask.sum() < 5:
        base_mask = np.ones(n, dtype=bool)

    med, spread = _robust_baseline(values[base_mask])
    rz = (values - med) / spread  # robust z for every record/channel
    feat_median = result.features[base_mask].median()
    normal_score = float(np.median(result.scores[base_mask]))

    out: list[dict] = []
    for (s, e) in intervals:
        L = max(10, e - s + 1)
        b0, a1 = max(0, s - L), min(n - 1, e + L)
        seg_scores = result.scores[s : e + 1]
        mean_score = float(seg_scores.mean())
        excess = mean_score - normal_score

        rows = []
        x_int = result.features.iloc[s : e + 1]
        for j, c in enumerate(channels):
            during = values[s : e + 1, j]
            before = values[b0:s, j] if s > b0 else np.array([])
            after = values[e + 1 : a1 + 1, j] if e < a1 else np.array([])
            dev = (during.mean() - med[j]) / spread[j]
            zseg = rz[s : e + 1, j]
            peak = float(zseg[np.argmax(np.abs(zseg))])
            onset = _onset(rz[:, j], b0, s, e)
            lead = None if onset is None else int(s - onset)
            dev_after = ((after.mean() - med[j]) / spread[j]) if after.size else None

            x_abl = x_int.copy()
            for suf in SUFFIXES:
                x_abl[f"{c}__{suf}"] = feat_median[f"{c}__{suf}"]
            abl_scores = -result.model.score_samples(x_abl.to_numpy())
            drop = mean_score - float(abl_scores.mean())
            frac = float(np.clip(drop / excess, 0.0, 1.0)) if excess > 0 else 0.0

            rows.append(
                {
                    "channel": c,
                    "deviation_sigma": float(dev),
                    "peak_sigma": peak,
                    "direction": "increase" if dev >= 0 else "decrease",
                    "baseline_median": float(med[j]),
                    "baseline_spread": float(spread[j]),
                    "mean_before": float(before.mean()) if before.size else None,
                    "mean_during": float(during.mean()),
                    "mean_after": float(after.mean()) if after.size else None,
                    "onset_lead_samples": lead,
                    "recovered_after": (abs(dev_after) < 2.0) if dev_after is not None else None,
                    "score_drop_fraction": frac,
                }
            )

        max_dev = max(abs(r["deviation_sigma"]) for r in rows) or 1.0
        max_frac = max(r["score_drop_fraction"] for r in rows)
        for r in rows:
            d = abs(r["deviation_sigma"]) / max_dev
            m = (r["score_drop_fraction"] / max_frac) if max_frac > 0 else 0.0
            r["evidence_score"] = round(0.5 * d + 0.5 * m, 4)
        rows.sort(key=lambda r: (r["evidence_score"], abs(r["deviation_sigma"])), reverse=True)
        for rank, r in enumerate(rows, start=1):
            r["rank"] = rank
            r["explanation"] = _explain(r)
        out.append({"start_index": s, "end_index": e, "candidates": rows, "method": METHOD})
    return out


def _explain(r: dict) -> str:
    parts = [
        f"Channel '{r['channel']}' averaged {abs(r['deviation_sigma']):.1f} baseline standard deviations "
        f"{'above' if r['direction'] == 'increase' else 'below'} its normal level during the anomaly "
        f"(largest single deviation {abs(r['peak_sigma']):.1f})."
    ]
    if r["score_drop_fraction"] > 0:
        parts.append(
            f"Replacing it with normal values removes about {r['score_drop_fraction'] * 100:.0f}% of the "
            "anomaly's excess score in the model."
        )
    else:
        parts.append("Replacing it with normal values does not reduce the anomaly score.")
    lead = r["onset_lead_samples"]
    if lead is None:
        parts.append("It did not show a clear deviation before the interval started.")
    elif lead > 0:
        parts.append(f"It began deviating {lead} sample(s) before the interval was flagged.")
    else:
        parts.append("Its deviation began inside the flagged interval.")
    if r["recovered_after"] is True:
        parts.append("It returned close to its baseline afterwards.")
    elif r["recovered_after"] is False:
        parts.append("It had not returned to its baseline in the period after the interval.")
    parts.append("This is a statistical association, not a proven cause.")
    return " ".join(parts)
