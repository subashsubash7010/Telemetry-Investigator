"""Response schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class DatasetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    source: str
    n_records: int
    channels: list[str]
    has_ground_truth: bool
    time_start: datetime | None
    time_end: datetime | None
    validation_report: dict[str, Any]
    preprocess_report: dict[str, Any] | None
    created_at: datetime


class AnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dataset_id: int
    status: str
    config: dict[str, Any]
    summary: dict[str, Any]
    created_at: datetime


class AnomalyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    analysis_id: int
    start_index: int
    end_index: int
    start_time: datetime
    end_time: datetime
    n_points: int
    n_flagged: int
    peak_score: float
    mean_score: float
    severity_index: float
    severity: str
    top_candidate: dict[str, Any] | None = None


class HealthOut(BaseModel):
    status: str
    version: str
    database: str
    datasets: int
    analyses: int
    time: datetime
