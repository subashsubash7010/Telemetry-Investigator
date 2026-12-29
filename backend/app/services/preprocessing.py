"""CSV validation and telemetry preprocessing."""
from __future__ import annotations

import io

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from ..utils.errors import ValidationFailed
from ..utils.serialization import jsonable

RESERVED_COLUMNS = {"label", "fault_channel", "anomaly_type"}
TIME_NAMES = ("timestamp", "time", "datetime", "date_time", "date", "utc")
MIN_NUMERIC_FRACTION = 0.5


# --------------------------------------------------------------------------- #
# Validation of uploaded / generated data
# --------------------------------------------------------------------------- #
def _read_csv(content: bytes) -> pd.DataFrame:
    if not content or not content.strip():
        raise ValidationFailed("The uploaded file is empty.")
    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(io.BytesIO(content), encoding=encoding)
        except UnicodeDecodeError as exc:
            last_error = exc
        except (pd.errors.EmptyDataError, pd.errors.ParserError) as exc:
            raise ValidationFailed(f"The file could not be parsed as CSV: {exc}") from exc
    raise ValidationFailed(f"The file encoding is not supported: {last_error}")


def _parse_timestamps(series: pd.Series) -> pd.Series:
    parsed = pd.to_datetime(series, errors="coerce", format="ISO8601")
    if parsed.isna().mean() > 0.5:
        parsed = pd.to_datetime(series, errors="coerce", format="mixed")
    if getattr(parsed.dt, "tz", None) is not None:
        parsed = parsed.dt.tz_convert("UTC").dt.tz_localize(None)
    return parsed


def _find_time_column(df: pd.DataFrame) -> str:
    lowered = {str(c).strip().lower(): c for c in df.columns}
    for name in TIME_NAMES:
        if name in lowered:
            return lowered[name]
    first = df.columns[0]
    if _parse_timestamps(df[first].astype(str)).notna().mean() >= 0.8:
        return first
    raise ValidationFailed(
        "No timestamp column found. Name the column 'timestamp' (ISO format such as 2025-01-01 00:00:00)."
    )


def validate_dataframe(df: pd.DataFrame, min_rows: int) -> tuple[pd.DataFrame, dict]:
    """Validate a raw DataFrame and return (normalised DataFrame, validation report).

    Normalised columns: timestamp, <numeric channels...>, optional label/fault_channel/anomaly_type.
    Raises ValidationFailed for fatal problems.
    """
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    df = df.loc[:, ~df.columns.str.startswith("Unnamed:")]
    if df.shape[1] < 2:
        raise ValidationFailed("The CSV needs a timestamp column and at least one numeric telemetry channel.")

    time_col = _find_time_column(df)
    n_read = len(df)
    ts = _parse_timestamps(df[time_col].astype(str))
    invalid_ts = int(ts.isna().sum())
    if invalid_ts == n_read:
        raise ValidationFailed(f"None of the values in column '{time_col}' could be parsed as timestamps.")

    warnings: list[str] = []
    channels: list[str] = []
    ignored: list[str] = []
    non_numeric: dict[str, int] = {}
    out = pd.DataFrame({"timestamp": ts})

    for col in df.columns:
        if col == time_col:
            continue
        lower = col.lower()
        if lower in RESERVED_COLUMNS:
            continue
        numeric = pd.to_numeric(df[col], errors="coerce")
        original_present = df[col].notna() & (df[col].astype(str).str.strip() != "")
        bad = int((original_present & numeric.isna()).sum())
        if numeric.notna().sum() / max(1, n_read) >= MIN_NUMERIC_FRACTION:
            numeric = numeric.replace([np.inf, -np.inf], np.nan)
            out[col] = numeric
            channels.append(col)
            if bad:
                non_numeric[col] = bad
                warnings.append(f"Channel '{col}': {bad} non-numeric value(s) were treated as missing.")
        else:
            ignored.append(col)

    if ignored:
        warnings.append("Ignored non-numeric column(s): " + ", ".join(ignored))
    if not channels:
        raise ValidationFailed("No numeric telemetry channels were found in the CSV.")

    has_truth = False
    lowered = {c.lower(): c for c in df.columns}
    if "label" in lowered:
        lab = pd.to_numeric(df[lowered["label"]], errors="coerce")
        if lab.dropna().isin([0, 1]).all() and lab.notna().any():
            out["label"] = lab.fillna(0).astype(int)
            has_truth = True
            for extra in ("fault_channel", "anomaly_type"):
                if extra in lowered:
                    out[extra] = df[lowered[extra]].fillna("").astype(str)
        else:
            warnings.append("Column 'label' was ignored because it is not made of 0/1 values.")

    out = out[out["timestamp"].notna()].reset_index(drop=True)
    if len(out) < min_rows:
        raise ValidationFailed(
            f"Too few valid records: {len(out)} found, at least {min_rows} are required."
        )
    if invalid_ts:
        warnings.append(f"{invalid_ts} row(s) with invalid timestamps were removed.")

    report = {
        "rows_read": n_read,
        "rows_kept": int(len(out)),
        "invalid_timestamp_rows": invalid_ts,
        "timestamp_column": time_col,
        "channels": channels,
        "ignored_columns": ignored,
        "non_numeric_values": non_numeric,
        "missing_per_channel": {c: int(out[c].isna().sum()) for c in channels},
        "has_ground_truth": has_truth,
        "warnings": warnings,
    }
    return out, jsonable(report)


def validate_csv_bytes(content: bytes, min_rows: int) -> tuple[pd.DataFrame, dict]:
    return validate_dataframe(_read_csv(content), min_rows)


# --------------------------------------------------------------------------- #
# Preprocessing
# --------------------------------------------------------------------------- #
def _outlier_inspection(series: pd.Series) -> dict:
    x = series.dropna()
    if x.empty:
        return {"iqr_outliers": 0, "robust_z_outliers": 0, "iqr_fence_low": None, "iqr_fence_high": None}
    q1, q3 = x.quantile(0.25), x.quantile(0.75)
    iqr = q3 - q1
    low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    med = x.median()
    mad = (x - med).abs().median() * 1.4826
    rz = ((x - med) / mad).abs() if mad > 0 else pd.Series(np.zeros(len(x)), index=x.index)
    return {
        "iqr_outliers": int(((x < low) | (x > high)).sum()),
        "robust_z_outliers": int((rz > 3.5).sum()),
        "iqr_fence_low": float(low),
        "iqr_fence_high": float(high),
    }


def preprocess(df: pd.DataFrame, channels: list[str], max_gap: int = 5) -> tuple[pd.DataFrame, dict]:
    """Clean a validated DataFrame.

    Steps: sort by time, remove duplicate timestamps, fill short gaps (linear interpolation,
    then edge fill), drop rows that cannot be filled, inspect outliers (reported, NOT removed),
    and report scaling parameters (StandardScaler statistics).
    """
    n_input = len(df)
    work = df.sort_values("timestamp", kind="stable").reset_index(drop=True)

    dup_mask = work.duplicated(subset="timestamp", keep="first")
    exact_dup = int(work.duplicated(keep="first").sum())
    duplicates_removed = int(dup_mask.sum())
    work = work.loc[~dup_mask].reset_index(drop=True)

    missing_before = {c: int(work[c].isna().sum()) for c in channels}
    indexed = work.set_index("timestamp")
    for c in channels:
        s = indexed[c].interpolate(method="linear", limit=max_gap, limit_area="inside")
        s = s.ffill(limit=max_gap).bfill(limit=max_gap)
        indexed[c] = s
    work = indexed.reset_index()
    missing_after = {c: int(work[c].isna().sum()) for c in channels}
    unfillable = work[channels].isna().any(axis=1)
    rows_dropped = int(unfillable.sum())
    work = work.loc[~unfillable].reset_index(drop=True)
    filled = {c: max(0, missing_before[c] - missing_after[c]) for c in channels}

    diffs = work["timestamp"].diff().dt.total_seconds().dropna()
    median_dt = float(diffs.median()) if len(diffs) else None
    irregular = int((diffs > 2 * median_dt).sum()) if median_dt else 0

    stats = {}
    outliers = {}
    constant = []
    scaler = StandardScaler().fit(work[channels].to_numpy(dtype=float))
    for i, c in enumerate(channels):
        col = work[c]
        stats[c] = {
            "mean": float(col.mean()),
            "std": float(col.std(ddof=0)),
            "min": float(col.min()),
            "max": float(col.max()),
            "scaler_mean": float(scaler.mean_[i]),
            "scaler_scale": float(scaler.scale_[i]),
        }
        outliers[c] = _outlier_inspection(col)
        if col.std(ddof=0) == 0:
            constant.append(c)

    warnings = []
    if constant:
        warnings.append("Constant channel(s) carry no information for detection: " + ", ".join(constant))
    if rows_dropped:
        warnings.append(f"{rows_dropped} row(s) had gaps longer than {max_gap} samples and were removed.")

    report = {
        "rows_input": n_input,
        "rows_output": int(len(work)),
        "duplicate_timestamps_removed": duplicates_removed,
        "exact_duplicate_rows": exact_dup,
        "missing_before": missing_before,
        "missing_filled": filled,
        "rows_dropped_unfillable": rows_dropped,
        "max_gap_samples": max_gap,
        "fill_method": "linear interpolation (inside gaps), then forward/backward fill at edges, limited to max_gap",
        "median_interval_seconds": median_dt,
        "irregular_intervals": irregular,
        "channel_stats": stats,
        "outlier_inspection": outliers,
        "scaling": "StandardScaler (zero mean, unit variance); the detector re-fits it on its training portion",
        "warnings": warnings,
    }
    return work, jsonable(report)
