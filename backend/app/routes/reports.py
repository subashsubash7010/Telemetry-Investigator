from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ..database import get_db
from ..services import analysis_service as svc
from ..services import report_service as rpt
from ..utils.errors import NotFoundError

router = APIRouter(prefix="/reports", tags=["reports"])


def _load(db: Session, analysis_id: int):
    a = svc.get_analysis(db, analysis_id)
    return a, svc.get_dataset(db, a.dataset_id)


@router.get("/{analysis_id}/summary")
def summary(analysis_id: int, db: Session = Depends(get_db)):
    a, ds = _load(db, analysis_id)
    return rpt.report_data(db, a, ds)


@router.get("/{analysis_id}/pdf")
def pdf(analysis_id: int, db: Session = Depends(get_db)):
    a, ds = _load(db, analysis_id)
    content = rpt.build_pdf(rpt.report_data(db, a, ds))
    return Response(content, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="telemetry_report_analysis_{a.id}.pdf"'})


@router.get("/{analysis_id}/anomalies.csv")
def anomalies_csv(analysis_id: int, db: Session = Depends(get_db)):
    a, _ = _load(db, analysis_id)
    return Response(rpt.anomalies_csv(db, a), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="anomalies_analysis_{a.id}.csv"'})


@router.get("/{analysis_id}/records.csv")
def records_csv(analysis_id: int, db: Session = Depends(get_db)):
    a, _ = _load(db, analysis_id)
    try:
        content = rpt.records_csv(a)
    except FileNotFoundError as exc:
        raise NotFoundError("Result data is missing; please re-run the analysis.") from exc
    return Response(content, media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="anomalous_records_analysis_{a.id}.csv"'})
