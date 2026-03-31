"""
api/compliance.py — Compliance summary, records, signed video URLs, doctor overrides.
"""
import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta

from db.database import get_db
from models.compliance import ComplianceNotesUpdate, ComplianceOverrideUpdate
from services import crud as db_service
from services.storage import get_signed_url
import db.models as sa_models

logger = logging.getLogger(__name__)
router = APIRouter(tags=["compliance"])

DOC_ID = "doctor-1"


@router.get("/api/patients/{patient_id}/compliance")
def get_compliance(patient_id: str, db: Session = Depends(get_db)):
    patient = db_service.get_patient(db, patient_id)
    if not patient or patient.doctor_id != DOC_ID:
        raise HTTPException(status_code=403, detail="Forbidden")
    records = db_service.list_compliance_records(db, patient_id)
    return {"patient": patient, "records": records}


@router.get("/api/patients/{patient_id}/compliance/calendar")
def get_compliance_calendar(
    patient_id: str,
    start_date: str = Query(None, description="YYYY-MM-DD"),
    end_date: str = Query(None, description="YYYY-MM-DD"),
    db: Session = Depends(get_db),
):
    """Returns compliance records grouped by date for the calendar view."""
    patient = db_service.get_patient(db, patient_id)
    if not patient or patient.doctor_id != DOC_ID:
        raise HTTPException(status_code=403, detail="Forbidden")

    # Default to last 30 days if no range given
    if not start_date or not end_date:
        ist_now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
        end_date = ist_now.strftime("%Y-%m-%d")
        start_date = (ist_now - timedelta(days=30)).strftime("%Y-%m-%d")

    records = db.query(sa_models.ComplianceRecord).filter(
        sa_models.ComplianceRecord.patient_id == patient_id,
        sa_models.ComplianceRecord.timestamp >= start_date,
        sa_models.ComplianceRecord.timestamp <= end_date + "T23:59:59",
    ).order_by(sa_models.ComplianceRecord.timestamp).all()

    # Group by date
    by_date: dict[str, list] = {}
    for r in records:
        date_str = (r.timestamp or r.completed_at or "")[:10]
        if not date_str:
            continue
        if date_str not in by_date:
            by_date[date_str] = []
        by_date[date_str].append({
            "task": r.task_name or "Task",
            "status": r.status or "unknown",
            "time": (r.completed_at or r.timestamp or "")[:16].replace("T", " "),
        })

    return [{"date": date, "tasks": tasks} for date, tasks in sorted(by_date.items())]


@router.get("/api/compliance/{record_id}/video-url")
async def get_video_url(record_id: str, db: Session = Depends(get_db)):
    record = db_service.get_compliance_record(db, record_id)
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    if not record.video_url:
        raise HTTPException(status_code=404, detail="No video for this record")
    signed_url = await get_signed_url(record.video_url, expiry_minutes=60)
    return {"signed_url": signed_url}


@router.put("/api/compliance/{record_id}/override")
def override_compliance(
    record_id: str,
    body: ComplianceOverrideUpdate,
    db: Session = Depends(get_db),
):
    db_service.update_compliance_record(
        db, record_id, {"doctor_override_status": body.status}
    )
    return {"updated": True}


@router.put("/api/compliance/{record_id}/notes")
def add_doctor_notes(
    record_id: str,
    body: ComplianceNotesUpdate,
    db: Session = Depends(get_db),
):
    db_service.update_compliance_record(
        db, record_id, {"doctor_notes": body.doctor_notes}
    )
    return {"updated": True}


@router.get("/api/patients/{patient_id}/report")
def get_compliance_report(patient_id: str, db: Session = Depends(get_db)):
    """Returns aggregated data for a patient's clinical compliance report."""
    data = db_service.get_compliance_report_data(db, patient_id)
    if not data:
        raise HTTPException(status_code=404, detail="Patient not found or no data")
    return data
