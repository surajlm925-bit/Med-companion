"""
api/alerts.py — Alert list and mark-as-read endpoints.
"""
import logging
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from db.database import get_db
from models.alert import Alert
from services import crud as db_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/alerts", tags=["alerts"])

DOC_ID = "doctor-1"

@router.get("", response_model=list[Alert])
def list_alerts(db: Session = Depends(get_db)):
    return db_service.list_alerts(db, DOC_ID)


@router.put("/{alert_id}/read", response_model=dict)
def mark_read(alert_id: str, db: Session = Depends(get_db)):
    db_service.mark_alert_read(db, alert_id)
    return {"updated": True}


@router.post("/mark-all-read", response_model=dict)
def mark_all_read(db: Session = Depends(get_db)):
    db_service.mark_all_alerts_read(db, DOC_ID)
    return {"updated": True}
