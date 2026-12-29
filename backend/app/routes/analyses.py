from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Analysis
from ..schemas.api import AnalysisOut, AnomalyOut
from ..schemas.config import AnalysisRequest
from ..services import analysis_service as svc

router = APIRouter(prefix="/analyses", tags=["analyses"])


@router.post("", response_model=AnalysisOut, status_code=201)
def create_analysis(req: AnalysisRequest, db: Session = Depends(get_db)):
    ds = svc.get_dataset(db, req.dataset_id)
    cfg = svc.get_settings(db)
    return svc.run_analysis(db, ds, req.config, cfg.max_gap_samples)


@router.get("", response_model=list[AnalysisOut])
def list_analyses(dataset_id: int | None = None, db: Session = Depends(get_db)):
    q = select(Analysis).order_by(Analysis.id.desc())
    if dataset_id is not None:
        q = q.where(Analysis.dataset_id == dataset_id)
    return list(db.scalars(q))


@router.get("/{analysis_id}", response_model=AnalysisOut)
def get_analysis(analysis_id: int, db: Session = Depends(get_db)):
    return svc.get_analysis(db, analysis_id)


@router.delete("/{analysis_id}", status_code=204)
def delete_analysis(analysis_id: int, db: Session = Depends(get_db)):
    svc.delete_analysis(db, svc.get_analysis(db, analysis_id))


@router.get("/{analysis_id}/anomalies", response_model=list[AnomalyOut])
def anomalies(
    analysis_id: int,
    start: datetime | None = None,
    end: datetime | None = None,
    severity: str | None = Query(None, pattern="^(Low|Medium|High|Critical)$"),
    limit: int = Query(500, ge=1, le=5000),
    db: Session = Depends(get_db),
):
    a = svc.get_analysis(db, analysis_id)
    return svc.anomalies_with_top(db, a, start, end, severity, limit)


@router.get("/{analysis_id}/series")
def series(
    analysis_id: int,
    start: datetime | None = None,
    end: datetime | None = None,
    max_points: int = Query(2000, ge=100, le=20000),
    db: Session = Depends(get_db),
):
    return svc.series(svc.get_analysis(db, analysis_id), start, end, max_points)


@router.get("/{analysis_id}/stats")
def stats(analysis_id: int, start: datetime | None = None, end: datetime | None = None, db: Session = Depends(get_db)):
    return svc.stats(db, svc.get_analysis(db, analysis_id), start, end)


@router.get("/{analysis_id}/investigation")
def investigation(analysis_id: int, anomaly_id: int | None = None, db: Session = Depends(get_db)):
    a = svc.get_analysis(db, analysis_id)
    return {"analysis_id": a.id, "investigations": svc.investigations_for(db, a, anomaly_id)}


@router.get("/{analysis_id}/analytics")
def analytics(analysis_id: int, db: Session = Depends(get_db)):
    return svc.analytics(db, svc.get_analysis(db, analysis_id))


@router.get("/{analysis_id}/evaluation")
def evaluation(analysis_id: int, db: Session = Depends(get_db)):
    return svc.evaluation(db, svc.get_analysis(db, analysis_id))
