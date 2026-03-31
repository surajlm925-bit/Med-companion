"""
api/admin.py — Admin specific operations.
"""
import logging
from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from db.database import get_db
from services import crud as db_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/admin", tags=["admin"])

DOC_ID = "doctor-1"


@router.post("/reset-database")
def reset_database(db: Session = Depends(get_db)):
    """Wipes all data from the database."""
    db_service.wipe_database(db)
    logger.warning("Database has been completely wiped.")
    return {"status": "success", "message": "Database reset to factory settings"}


@router.post("/seed-test-data")
def seed_test_data(db: Session = Depends(get_db)):
    """
    Seeds the database with realistic test data:
    - 2 patients (one active/compliant, one struggling)
    - Multiple schedules per patient
    - Task templates for the library
    - Alerts for the dashboard
    """
    today = date.today()
    start = (today - timedelta(days=7)).isoformat()
    end = (today + timedelta(days=21)).isoformat()

    # ── Task Templates ─────────────────────────────────────────────
    templates = [
        {
            "doctor_id": DOC_ID,
            "task_type": "exercise",
            "name": "Resistance Band Shoulder Stretch",
            "description": "Gentle shoulder mobility exercise using a resistance band. Ideal for post-op recovery.",
            "default_sets": 3,
            "default_reps": 12,
            "default_instructions": "Keep your back straight. Slow and controlled movements only.",
        },
        {
            "doctor_id": DOC_ID,
            "task_type": "exercise",
            "name": "Seated Knee Extension",
            "description": "Strengthens the quadriceps. Suitable for patients with limited mobility.",
            "default_sets": 3,
            "default_reps": 15,
            "default_instructions": "Hold for 2 seconds at the top. Do not lock the knee.",
        },
        {
            "doctor_id": DOC_ID,
            "task_type": "exercise",
            "name": "Deep Breathing Exercise",
            "description": "Diaphragmatic breathing to improve lung capacity and reduce anxiety.",
            "default_sets": 1,
            "default_reps": 10,
            "default_instructions": "Inhale for 4 counts, hold for 4, exhale for 6.",
        },
        {
            "doctor_id": DOC_ID,
            "task_type": "general",
            "name": "Blood Pressure Measurement",
            "description": "Daily blood pressure monitoring. Record both systolic and diastolic readings.",
            "default_instructions": "Sit quietly for 5 minutes before measuring. Use left arm.",
        },
    ]
    created_templates = [db_service.create_task_template(db, t) for t in templates]

    # ── Patient 1: Active & Compliant ─────────────────────────────
    patient1_data = {
        "doctor_id": DOC_ID,
        "name": "Ravi Sharma",
        "age": 58,
        "phone": "+91-9876543210",
        "condition": "Post-knee replacement rehabilitation",
        "notes": "Recovering well. Needs encouragement with morning exercises.",
        "overall_compliance_score": 88.0,
    }
    p1 = db_service.create_patient(db, patient1_data)
    db_service.update_patient(db, p1.id, {"status": "active"})

    schedules_p1 = [
        {
            "patient_id": p1.id,
            "task_type": "medicine",
            "task_name": "Celecoxib 200mg",
            "dosage": "1 capsule",
            "special_instructions": "Take with food. Avoid NSAIDs.",
            "times": ["08:00", "20:00"],
            "frequency": "daily",
            "start_date": start,
            "end_date": end,
        },
        {
            "patient_id": p1.id,
            "task_type": "exercise",
            "task_name": "Seated Knee Extension",
            "target_sets": created_templates[1].default_sets,
            "target_reps": created_templates[1].default_reps,
            "special_instructions": created_templates[1].default_instructions,
            "instruction_video_url": "",
            "times": ["09:00"],
            "frequency": "daily",
            "start_date": start,
            "end_date": end,
        },
        {
            "patient_id": p1.id,
            "task_type": "medicine",
            "task_name": "Calcium + Vitamin D3",
            "dosage": "1 tablet",
            "special_instructions": "Take after dinner.",
            "times": ["21:00"],
            "frequency": "daily",
            "start_date": start,
            "end_date": end,
        },
    ]
    for s in schedules_p1:
        db_service.create_schedule(db, s)

    # Add alert for patient 1
    db_service.create_alert(db, {
        "doctor_id": DOC_ID,
        "patient_id": p1.id,
        "severity": "low",
        "alert_type": "missed_tasks",
        "message": f"{p1.name} missed their morning exercise yesterday.",
    })

    # ── Patient 2: Struggling / Low Compliance ────────────────────
    patient2_data = {
        "doctor_id": DOC_ID,
        "name": "Meera Patel",
        "age": 42,
        "phone": "+91-9988776655",
        "condition": "Hypertension & Anxiety Management",
        "notes": "Frequently forgets evening medication. Consider follow-up call.",
        "overall_compliance_score": 41.0,
    }
    p2 = db_service.create_patient(db, patient2_data)
    db_service.update_patient(db, p2.id, {"status": "active"})

    schedules_p2 = [
        {
            "patient_id": p2.id,
            "task_type": "medicine",
            "task_name": "Amlodipine 5mg",
            "dosage": "1 tablet",
            "special_instructions": "Take in the morning with water.",
            "times": ["07:30"],
            "frequency": "daily",
            "start_date": start,
            "end_date": end,
        },
        {
            "patient_id": p2.id,
            "task_type": "exercise",
            "task_name": "Deep Breathing Exercise",
            "target_sets": created_templates[2].default_sets,
            "target_reps": created_templates[2].default_reps,
            "special_instructions": created_templates[2].default_instructions,
            "times": ["08:00", "22:00"],
            "frequency": "daily",
            "start_date": start,
            "end_date": end,
        },
        {
            "patient_id": p2.id,
            "task_type": "general",
            "task_name": "Blood Pressure Measurement",
            "special_instructions": created_templates[3].default_instructions,
            "times": ["08:30", "20:30"],
            "frequency": "daily",
            "start_date": start,
            "end_date": end,
        },
    ]
    for s in schedules_p2:
        db_service.create_schedule(db, s)

    # Add high-severity alert for patient 2
    db_service.create_alert(db, {
        "doctor_id": DOC_ID,
        "patient_id": p2.id,
        "severity": "high",
        "type": "low_compliance",
        "title": "Low Compliance Alert",
        "message": f"{p2.name} compliance has dropped to 41%. Last 3 BP readings were not recorded.",
    })
    db_service.create_alert(db, {
        "doctor_id": DOC_ID,
        "patient_id": p2.id,
        "severity": "medium",
        "type": "missed_task",
        "title": "Frequent Missed Medication",
        "message": f"{p2.name} missed evening Amlodipine 4 times this week.",
    })

    logger.info("Test data seeded successfully.")
    return {
        "status": "success",
        "message": "Test data seeded",
        "patients": [p1.id, p2.id],
        "templates": len(created_templates),
    }
