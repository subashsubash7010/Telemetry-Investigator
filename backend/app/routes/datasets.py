from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import Dataset
from ..schemas.api import DatasetOut
from ..schemas.config import SimulationRequest
from ..services import analysis_service as svc
from ..services.preprocessing import validate_csv_bytes, validate_dataframe
from ..services.simulator import generate_telemetry
from ..utils.errors import PayloadTooLarge, ValidationFailed

router = APIRouter(prefix="/datasets", tags=["datasets"])


@router.get("", response_model=list[DatasetOut])
def list_datasets(db: Session = Depends(get_db)):
    return list(db.scalars(select(Dataset).order_by(Dataset.id.desc())))


@router.post("/simulate", response_model=DatasetOut, status_code=201)
def simulate(req: SimulationRequest, db: Session = Depends(get_db)):
    df = generate_telemetry(
        n_records=req.n_records,
        interval_seconds=req.interval_seconds,
        seed=req.seed,
        anomaly_count=req.anomaly_count,
        noise_level=req.noise_level,
    )
    df, report = validate_dataframe(df, settings.MIN_ROWS)
    report["simulation"] = req.model_dump()
    return svc.create_dataset(db, req.name, "simulated", df, report)


@router.post("/upload", response_model=DatasetOut, status_code=201)
async def upload(file: UploadFile = File(...), name: str | None = Form(None), db: Session = Depends(get_db)):
    filename = file.filename or "upload.csv"
    if not filename.lower().endswith(".csv"):
        raise ValidationFailed("Only .csv files are supported.")
    limit = settings.MAX_UPLOAD_MB * 1024 * 1024
    content = await file.read(limit + 1)
    if len(content) > limit:
        raise PayloadTooLarge(f"The file is larger than the {settings.MAX_UPLOAD_MB} MB limit.")
    df, report = validate_csv_bytes(content, settings.MIN_ROWS)
    report["filename"] = filename
    return svc.create_dataset(db, (name or Path(filename).stem).strip() or "Uploaded telemetry", "upload", df, report)


@router.get("/{dataset_id}", response_model=DatasetOut)
def get_dataset(dataset_id: int, db: Session = Depends(get_db)):
    return svc.get_dataset(db, dataset_id)


@router.get("/{dataset_id}/data")
def dataset_data(
    dataset_id: int,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    start: datetime | None = None,
    end: datetime | None = None,
    db: Session = Depends(get_db),
):
    return svc.dataset_page(svc.get_dataset(db, dataset_id), offset, limit, start, end)


@router.post("/{dataset_id}/preprocess")
def preprocess_dataset(dataset_id: int, db: Session = Depends(get_db)):
    ds = svc.get_dataset(db, dataset_id)
    cfg = svc.get_settings(db)
    report = svc.run_preprocessing(db, ds, cfg.max_gap_samples)
    return {"dataset_id": ds.id, "report": report}


@router.delete("/{dataset_id}", status_code=204)
def delete_dataset(dataset_id: int, db: Session = Depends(get_db)):
    svc.delete_dataset(db, svc.get_dataset(db, dataset_id))
