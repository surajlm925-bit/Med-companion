"""
api/dashboard.py — Dashboard overview stats endpoint.
"""
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from db.database import get_db
from db import models
from services import crud as db_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

STATUS_COMPLETED = {"completed", "completed_late", "partial"}
STATUS_MISSED = {"missed"}
DOC_ID = "doctor-1"

@router.get("/overview")
def get_overview(db: Session = Depends(get_db)):
    patients = db_service.list_patients(db, DOC_ID)
    active_patients = [p for p in patients if getattr(p, "status", None) == "active" or getattr(p, "status", None) == "pending_onboarding"]

    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    tasks_today = 0
    completed_today = 0
    missed_today = 0

    patient_stats = []
    
    for patient in active_patients:
        # Count today's reminders (all reminders scheduled for today)
        today_reminders = db.query(models.Reminder).filter(
            models.Reminder.patient_id == patient.id,
            models.Reminder.scheduled_for.like(f"{today_str}%"),
        ).all()
        tasks_today += len(today_reminders)

        # Count completed/missed from today's compliance records
        records = db_service.list_compliance_records(db, patient.id, limit=50)
        today_records = [
            r for r in records
            if r.timestamp and r.timestamp[:10] == today_str
        ]
        completed_today += sum(
            1 for r in today_records if r.status in STATUS_COMPLETED
        )
        missed_today += sum(
            1 for r in today_records if r.status in STATUS_MISSED
        )
        patient_stats.append({
            "id": patient.id,
            "name": patient.name,
            "overall_compliance_score": getattr(patient, "overall_compliance_score", 0.0),
            "status": patient.status,
            "onboarding_code": patient.onboarding_code
        })

    return {
        "total_active_patients": len(active_patients),
        "tasks_today": tasks_today,
        "completed_today": completed_today,
        "missed_today": missed_today,
        "patients": sorted(
            patient_stats,
            key=lambda p: p.get("overall_compliance_score", 0),
            reverse=True
        ),
    }
