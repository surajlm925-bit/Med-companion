"""
services/crud.py — SQLAlchemy CRUD operations for all database entities.
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
import secrets
import string

from db import models


def generate_onboarding_code(length: int = 6) -> str:
    chars = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(chars) for _ in range(length))


# ──────────────────────────────────────────────
# PATIENTS
# ──────────────────────────────────────────────

def create_patient(db: Session, data: dict) -> models.Patient:
    data["onboarding_code"] = generate_onboarding_code()
    data["status"] = "pending_onboarding"
    data["overall_compliance_score"] = 0.0
    
    db_patient = models.Patient(**data)
    db.add(db_patient)
    db.commit()
    db.refresh(db_patient)
    return db_patient


def get_patient(db: Session, patient_id: str) -> Optional[models.Patient]:
    return db.query(models.Patient).filter(models.Patient.id == patient_id).first()


def list_patients(db: Session, doctor_id: str) -> List[models.Patient]:
    return db.query(models.Patient).filter(models.Patient.doctor_id == doctor_id).all()


def update_patient(db: Session, patient_id: str, data: dict) -> None:
    db.query(models.Patient).filter(models.Patient.id == patient_id).update(data)
    db.commit()


def get_patient_by_onboarding_code(db: Session, code: str) -> Optional[models.Patient]:
    return db.query(models.Patient).filter(models.Patient.onboarding_code == code).first()


def get_patient_by_chat_id(db: Session, chat_id: str) -> Optional[models.Patient]:
    return db.query(models.Patient).filter(models.Patient.telegram_chat_id == chat_id).first()


def delete_patient(db: Session, patient_id: str) -> bool:
    """Delete a patient and all of their related records using ORM cascades."""
    patient = get_patient(db, patient_id)
    if not patient:
        return False

    db.delete(patient)
    db.commit()
    return True


def wipe_database(db: Session) -> None:
    """Wipes all data from all tables. Used for factory reset."""
    db.query(models.ComplianceRecord).delete()
    db.query(models.Reminder).delete()
    db.query(models.Schedule).delete()
    db.query(models.Alert).delete()
    db.query(models.Patient).delete()
    db.query(models.TaskTemplate).delete()
    db.commit()


# ──────────────────────────────────────────────
# TASK TEMPLATES
# ──────────────────────────────────────────────

def create_task_template(db: Session, data: dict) -> models.TaskTemplate:
    tpl = models.TaskTemplate(**data)
    db.add(tpl)
    db.commit()
    db.refresh(tpl)
    return tpl


def list_task_templates(db: Session, doctor_id: str) -> list:
    return db.query(models.TaskTemplate).filter(
        models.TaskTemplate.doctor_id == doctor_id
    ).order_by(models.TaskTemplate.created_at.desc()).all()


def get_task_template(db: Session, template_id: str) -> models.TaskTemplate | None:
    return db.query(models.TaskTemplate).filter(models.TaskTemplate.id == template_id).first()


def delete_task_template(db: Session, template_id: str) -> bool:
    tpl = get_task_template(db, template_id)
    if not tpl:
        return False
    db.delete(tpl)
    db.commit()
    return True


# ──────────────────────────────────────────────
# SCHEDULES
# ──────────────────────────────────────────────

def create_schedule(db: Session, data: dict) -> models.Schedule:
    data["is_active"] = True
    
    # ensure dates are strings (if they come as date objects)
    for field in ("start_date", "end_date"):
        if hasattr(data.get(field), "isoformat"):
            data[field] = data[field].isoformat()
            
    db_schedule = models.Schedule(**data)
    db.add(db_schedule)
    db.commit()
    db.refresh(db_schedule)
    return db_schedule


def list_schedules(db: Session, patient_id: str) -> List[models.Schedule]:
    return db.query(models.Schedule).filter(
        models.Schedule.patient_id == patient_id,
        models.Schedule.is_active == True
    ).all()


def list_all_active_schedules(db: Session) -> List[models.Schedule]:
    return db.query(models.Schedule).filter(models.Schedule.is_active == True).all()


def delete_schedule(db: Session, schedule_id: str) -> None:
    db.query(models.Schedule).filter(models.Schedule.id == schedule_id).update({"is_active": False})
    db.commit()


# ──────────────────────────────────────────────
# REMINDERS
# ──────────────────────────────────────────────

def create_reminder(db: Session, data: dict) -> models.Reminder:
    db_reminder = models.Reminder(**data)
    db.add(db_reminder)
    db.commit()
    db.refresh(db_reminder)
    return db_reminder


def get_reminder(db: Session, reminder_id: str) -> Optional[models.Reminder]:
    return db.query(models.Reminder).filter(models.Reminder.id == reminder_id).first()


def get_pending_reminder_for_patient(db: Session, patient_id: str) -> Optional[models.Reminder]:
    return db.query(models.Reminder).filter(
        models.Reminder.patient_id == patient_id,
        models.Reminder.status == "sent"
    ).order_by(desc(models.Reminder.scheduled_for)).first()


def update_reminder(db: Session, reminder_id: str, data: dict) -> None:
    db.query(models.Reminder).filter(models.Reminder.id == reminder_id).update(data)
    db.commit()


# ──────────────────────────────────────────────
# COMPLIANCE RECORDS
# ──────────────────────────────────────────────

def create_compliance_record(db: Session, data: dict) -> models.ComplianceRecord:
    # Auto-fetch recording instructions if not provided but schedule is known
    if not data.get("recording_instructions") and data.get("schedule_id"):
        schedule = db.query(models.Schedule).filter(models.Schedule.id == data["schedule_id"]).first()
        if schedule and schedule.task_template_id:
            template = db.query(models.TaskTemplate).filter(models.TaskTemplate.id == schedule.task_template_id).first()
            if template:
                data["recording_instructions"] = template.recording_instructions

    db_record = models.ComplianceRecord(**data)
    db.add(db_record)
    db.commit()
    db.refresh(db_record)
    return db_record


def get_compliance_record(db: Session, record_id: str) -> Optional[models.ComplianceRecord]:
    return db.query(models.ComplianceRecord).filter(models.ComplianceRecord.id == record_id).first()


def list_compliance_records(db: Session, patient_id: str, limit: int = 30) -> List[models.ComplianceRecord]:
    return db.query(models.ComplianceRecord).filter(
        models.ComplianceRecord.patient_id == patient_id
    ).order_by(desc(models.ComplianceRecord.timestamp)).limit(limit).all()


def update_compliance_record(db: Session, record_id: str, data: dict) -> None:
    db.query(models.ComplianceRecord).filter(models.ComplianceRecord.id == record_id).update(data)
    db.commit()


# ──────────────────────────────────────────────
# ALERTS
# ──────────────────────────────────────────────

def create_alert(db: Session, data: dict) -> models.Alert:
    data["is_read"] = False
    db_alert = models.Alert(**data)
    db.add(db_alert)
    db.commit()
    db.refresh(db_alert)
    return db_alert


def list_alerts(db: Session, doctor_id: str) -> List[models.Alert]:
    return db.query(models.Alert).filter(
        models.Alert.doctor_id == doctor_id
    ).order_by(desc(models.Alert.created_at)).limit(50).all()


def mark_alert_read(db: Session, alert_id: str) -> None:
    db.query(models.Alert).filter(models.Alert.id == alert_id).update({"is_read": True})
    db.commit()


def mark_all_alerts_read(db: Session, doctor_id: str) -> None:
    db.query(models.Alert).filter(models.Alert.doctor_id == doctor_id).update({"is_read": True})
    db.commit()


def get_compliance_report_data(db: Session, patient_id: str) -> dict:
    """Aggregates all data needed for a patient's compliance report."""
    patient = get_patient(db, patient_id)
    if not patient:
        return {}

    records = list_compliance_records(db, patient_id, limit=100)
    
    # Calculate stats
    total = len(records)
    compliant = sum(1 for r in records if r.is_compliant)
    avg_score = sum(r.ai_analysis.get("overall_score", 0) for r in records if r.ai_analysis) / max(total, 1)

    # Group by exercise type
    exercises = {}
    for r in records:
        if r.task_type == "exercise":
            name = r.task_name
            if name not in exercises:
                exercises[name] = {"count": 0, "compliant": 0, "scores": []}
            exercises[name]["count"] += 1
            if r.is_compliant:
                exercises[name]["compliant"] += 1
            if r.ai_analysis:
                exercises[name]["scores"].append(r.ai_analysis.get("overall_score", 0))

    exercise_stats = []
    for name, stats in exercises.items():
        exercise_stats.append({
            "name": name,
            "total": stats["count"],
            "compliance_rate": round((stats["compliant"] / stats["count"]) * 100, 1),
            "avg_score": round(sum(stats["scores"]) / len(stats["scores"]), 1) if stats["scores"] else 0
        })

    return {
        "patient": {
            "name": patient.name,
            "condition": patient.condition,
            "score": patient.overall_compliance_score,
            "joined": patient.created_at
        },
        "summary": {
            "total_tasks": total,
            "compliant_tasks": compliant,
            "compliance_percentage": round((compliant / max(total, 1)) * 100, 1),
            "avg_form_score": round(avg_score, 1)
        },
        "exercises": exercise_stats,
        "recent_records": [
            {
                "id": r.id,
                "task": r.task_name,
                "status": r.status,
                "score": r.ai_analysis.get("overall_score") if r.ai_analysis else None,
                "date": r.timestamp,
                "doctor_notes": r.doctor_notes
            } for r in records[:10]
        ]
    }
