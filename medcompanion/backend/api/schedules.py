"""
api/schedules.py — Schedule CRUD endpoints.
"""
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from db.database import get_db
from models.schedule import Schedule, ScheduleCreate
from services import crud as db_service

logger = logging.getLogger(__name__)
router = APIRouter(tags=["schedules"])

DOC_ID = "doctor-1"


@router.get("/api/patients/{patient_id}/schedules", response_model=list[Schedule])
def list_schedules(patient_id: str, db: Session = Depends(get_db)):
    patient = db_service.get_patient(db, patient_id)
    if not patient or patient.doctor_id != DOC_ID:
        raise HTTPException(status_code=403, detail="Forbidden")
    return db_service.list_schedules(db, patient_id)


@router.post(
    "/api/patients/{patient_id}/schedules",
    response_model=Schedule,
    status_code=status.HTTP_201_CREATED,
)
def create_schedule(
    patient_id: str,
    body: ScheduleCreate,
    db: Session = Depends(get_db),
):
    patient = db_service.get_patient(db, patient_id)
    if not patient or patient.doctor_id != DOC_ID:
        raise HTTPException(status_code=403, detail="Forbidden")
    data = body.model_dump()
    data["patient_id"] = patient_id

    # If a task_template_id is provided, pull defaults from the template
    # for any fields the request body did not explicitly set.
    if data.get("task_template_id"):
        template = db_service.get_task_template(db, data["task_template_id"])
        if template:
            if not data.get("special_instructions") and template.default_instructions:
                data["special_instructions"] = template.default_instructions
            if not data.get("target_sets") and template.default_sets:
                data["target_sets"] = template.default_sets
            if not data.get("target_reps") and template.default_reps:
                data["target_reps"] = template.default_reps
            if not data.get("instruction_video_url") and template.instruction_video_url:
                data["instruction_video_url"] = template.instruction_video_url

    return db_service.create_schedule(db, data)


@router.delete("/api/schedules/{schedule_id}", response_model=dict)
def delete_schedule(schedule_id: str, db: Session = Depends(get_db)):
    db_service.delete_schedule(db, schedule_id)
    return {"deleted": True}
