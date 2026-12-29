"""File storage for telemetry data and per-record analysis results (CSV files)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from ..config import settings


def _dataset_file(dataset_id: int, kind: str) -> Path:
    return settings.datasets_dir / f"{dataset_id}_{kind}.csv"


def _analysis_file(analysis_id: int) -> Path:
    return settings.analyses_dir / f"{analysis_id}_points.csv"


def save_dataset_frame(dataset_id: int, df: pd.DataFrame, kind: str = "raw") -> None:
    settings.ensure_dirs()
    df.to_csv(_dataset_file(dataset_id, kind), index=False)


def load_dataset_frame(dataset_id: int, kind: str = "raw") -> pd.DataFrame:
    path = _dataset_file(dataset_id, kind)
    if not path.exists():
        raise FileNotFoundError(path)
    df = pd.read_csv(path, parse_dates=["timestamp"])
    for col in ("fault_channel", "anomaly_type"):
        if col in df.columns:
            df[col] = df[col].fillna("").astype(str)
    return df


def has_clean_frame(dataset_id: int) -> bool:
    return _dataset_file(dataset_id, "clean").exists()


def save_points(analysis_id: int, df: pd.DataFrame) -> None:
    settings.ensure_dirs()
    df.to_csv(_analysis_file(analysis_id), index=False)


def load_points(analysis_id: int) -> pd.DataFrame:
    path = _analysis_file(analysis_id)
    if not path.exists():
        raise FileNotFoundError(path)
    df = pd.read_csv(path, parse_dates=["timestamp"])
    for col in ("fault_channel", "anomaly_type"):
        if col in df.columns:
            df[col] = df[col].fillna("").astype(str)
    return df


def delete_dataset_files(dataset_id: int) -> None:
    for kind in ("raw", "clean"):
        _dataset_file(dataset_id, kind).unlink(missing_ok=True)


def delete_analysis_files(analysis_id: int) -> None:
    _analysis_file(analysis_id).unlink(missing_ok=True)
