"""Configuration schemas shared by API routes and ML services."""
from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class DetectionConfig(BaseModel):
    contamination: float = Field(0.02, gt=0.0, le=0.3, description="Expected fraction of anomalous records")
    n_estimators: int = Field(200, ge=10, le=1000)
    window_size: int = Field(5, ge=2, le=100, description="Rolling window for temporal features")
    train_fraction: float = Field(1.0, ge=0.1, le=1.0, description="Leading fraction of data used to fit the model")
    random_state: int = Field(42, ge=0)
    merge_gap: int = Field(6, ge=0, le=100, description="Merge flagged records separated by <= this many samples")
    min_interval_length: int = Field(3, ge=1, le=1000, description="Discard intervals shorter than this")
    channels: list[str] | None = Field(None, description="Subset of channels to analyse (default: all)")


class SimulationRequest(BaseModel):
    name: str = Field("Simulated telemetry", min_length=1, max_length=200)
    n_records: int = Field(2000, ge=100, le=50000)
    interval_seconds: int = Field(60, ge=1, le=3600)
    seed: int = Field(42, ge=0)
    anomaly_count: int = Field(4, ge=0, le=20)
    noise_level: float = Field(1.0, ge=0.1, le=5.0)


class AnalysisRequest(BaseModel):
    dataset_id: int = Field(..., ge=1)
    config: DetectionConfig = Field(default_factory=DetectionConfig)


class SettingsPayload(BaseModel):
    detection: DetectionConfig = Field(default_factory=DetectionConfig)
    simulation: SimulationRequest = Field(default_factory=SimulationRequest)
    max_gap_samples: int = Field(5, ge=0, le=100)


class ResetRequest(BaseModel):
    scope: str = Field("analyses", pattern="^(analyses|all)$")
    confirm: bool = False

    @model_validator(mode="after")
    def _need_confirm(self):
        return self
