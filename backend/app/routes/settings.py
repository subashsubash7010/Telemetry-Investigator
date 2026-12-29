from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas.config import ResetRequest, SettingsPayload
from ..services import analysis_service as svc
from ..utils.errors import ValidationFailed

router = APIRouter(tags=["settings"])


@router.get("/settings", response_model=SettingsPayload)
def read_settings(db: Session = Depends(get_db)):
    return svc.get_settings(db)


@router.put("/settings", response_model=SettingsPayload)
def update_settings(payload: SettingsPayload, db: Session = Depends(get_db)):
    return svc.save_settings(db, payload)


@router.post("/reset")
def reset(req: ResetRequest, db: Session = Depends(get_db)):
    if not req.confirm:
        raise ValidationFailed("Reset must be confirmed explicitly (confirm=true).")
    return svc.reset(db, req.scope)
