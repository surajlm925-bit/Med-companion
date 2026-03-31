"""
api/patients.py — Patient CRUD endpoints.
"""
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from db.database import get_db
from models.patient import Patient, PatientCreate, PatientUpdate
from models.reminder import Reminder as ReminderModel
from services import crud as db_service
from datetime import datetime, timezone

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/patients", tags=["patients"])

# Hardcoded for POC
DOC_ID = "doctor-1"


@router.get("", response_model=list[Patient])
def list_patients(db: Session = Depends(get_db)):
    return db_service.list_patients(db, DOC_ID)


@router.post("", response_model=Patient, status_code=status.HTTP_201_CREATED)
def create_patient(body: PatientCreate, db: Session = Depends(get_db)):
    data = body.model_dump()
    data["doctor_id"] = DOC_ID
    return db_service.create_patient(db, data)


@router.get("/{patient_id}", response_model=Patient)
def get_patient(patient_id: str, db: Session = Depends(get_db)):
    patient = db_service.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    if patient.doctor_id != DOC_ID:
        raise HTTPException(status_code=403, detail="Forbidden")
    return patient


@router.put("/{patient_id}", response_model=dict)
def update_patient(
    patient_id: str,
    body: PatientUpdate,
    db: Session = Depends(get_db),
):
    patient = db_service.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    if patient.doctor_id != DOC_ID:
        raise HTTPException(status_code=403, detail="Forbidden")
    updates = body.model_dump(exclude_none=True)
    db_service.update_patient(db, patient_id, updates)
    return {"updated": True}


@router.delete("/{patient_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_patient(patient_id: str, db: Session = Depends(get_db)):
    patient = db_service.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    if patient.doctor_id != DOC_ID:
        raise HTTPException(status_code=403, detail="Forbidden")
    
    success = db_service.delete_patient(db, patient_id)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete patient")


@router.get("/{patient_id}/reminders/today")
def get_patient_reminders_today(patient_id: str, db: Session = Depends(get_db)):
    """Return today's tasks for the patient — combines active schedules with reminder status."""
    patient = db_service.get_patient(db, patient_id)
    if not patient or patient.doctor_id != DOC_ID:
        raise HTTPException(status_code=403, detail="Forbidden")

    from datetime import timedelta, timezone as tz
    import db.models as sa_models

    ist_now = datetime.now(tz(timedelta(hours=5, minutes=30)))
    today_str = ist_now.strftime("%Y-%m-%d")
    today_weekday = ist_now.strftime("%a").lower()  # mon, tue, wed, …

    # All active schedules for this patient
    schedules = db.query(sa_models.Schedule).filter(
        sa_models.Schedule.patient_id == patient_id,
        sa_models.Schedule.is_active == True,
    ).all()

    # All reminders created today for this patient
    todays_reminders = db.query(sa_models.Reminder).filter(
        sa_models.Reminder.patient_id == patient_id,
        sa_models.Reminder.scheduled_for.like(f"{today_str}%"),
    ).all()
    reminder_map: dict[str, sa_models.Reminder] = {r.schedule_id: r for r in todays_reminders}

    # Also check for compliance records completed today
    todays_records = db.query(sa_models.ComplianceRecord).filter(
        sa_models.ComplianceRecord.patient_id == patient_id,
        sa_models.ComplianceRecord.timestamp.like(f"{today_str}%"),
    ).all()
    completed_schedule_ids = {r.schedule_id for r in todays_records if r.status in ("completed", "completed_late", "partial")}

    results = []
    for schedule in schedules:
        times = schedule.times
        if isinstance(times, str):
            import json
            try:
                times = json.loads(times)
            except Exception:
                times = []
        if not isinstance(times, list):
            continue

        reminder = reminder_map.get(schedule.id)
        already_completed = schedule.id in completed_schedule_ids

        for t in times:
            if already_completed:
                status = "completed"
            elif reminder and reminder.status in ("sent", "responded"):
                status = "pending"
            elif reminder and reminder.status == "completed":
                status = "completed"
            elif reminder and reminder.status == "missed":
                status = "missed"
            else:
                # No reminder yet — task is still pending for today
                status = "pending"

            results.append({
                "id": reminder.id if reminder else f"schedule-{schedule.id}-{t}",
                "schedule_id": schedule.id,
                "patient_id": patient_id,
                "doctor_id": patient.doctor_id,
                "task_type": schedule.task_type,
                "task_name": schedule.task_name,
                "scheduled_time": f"{today_str}T{t}:00",
                "scheduled_for": f"{today_str}T{t}:00",
                "sent_at": reminder.sent_at if reminder else None,
                "status": status,
                "followup_count": reminder.followup_count if reminder else 0,
                "video_gcs_url": reminder.video_gcs_url if reminder else None,
                "compliance_record_id": reminder.compliance_record_id if reminder else None,
                "created_at": reminder.created_at if reminder else schedule.created_at,
            })

    # Sort by scheduled time
    results.sort(key=lambda x: x.get("scheduled_time", ""))
    return results
