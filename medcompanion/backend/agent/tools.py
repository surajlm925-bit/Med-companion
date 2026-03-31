"""
agent/tools.py — All 8 ADK agent tool functions.
"""
import logging
from datetime import datetime, timezone

from telegram import Bot

from config import get_settings
from db.database import SessionLocal
from services import crud as db_service
from services.compliance_scorer import update_patient_score
from services.alert_engine import check_and_create_alerts, create_side_effect_alert

logger = logging.getLogger(__name__)


def get_bot() -> Bot:
    return Bot(token=get_settings().telegram_bot_token)


# ── Tool 1 ────────────────────────────────────────────────────────────────────

def get_pending_reminder(patient_id: str) -> dict:
    with SessionLocal() as db:
        reminder = db_service.get_pending_reminder_for_patient(db, patient_id)
        if not reminder:
            return {"found": False}
        
        # Get associated schedule info
        from db import models
        schedule = db.query(models.Schedule).filter(models.Schedule.id == reminder.schedule_id).first()
        
        return {
            "found": True,
            "reminder_id": reminder.id,
            "task_type": schedule.task_type if schedule else "unknown",
            "task_name": schedule.task_name if schedule else "unknown",
            "scheduled_time": str(reminder.scheduled_for),
            "schedule_id": reminder.schedule_id,
        }


# ── Tool 2 ────────────────────────────────────────────────────────────────────

def analyze_medicine_video(video_path: str) -> dict:
    from analysis.frames import extract_n_frames
    from analysis.medicine import analyze_medicine_video as _analyze
    
    frames_b64 = extract_n_frames(video_path)
    if not frames_b64:
        return {"error": "Failed to extract frames from video."}
        
    return _analyze(frames_b64)


# ── Tool 3 ────────────────────────────────────────────────────────────────────

def analyze_exercise_video(video_path: str, exercise_name: str, target_reps: int) -> dict:
    from analysis.exercise import analyze_exercise_video as _analyze
    return _analyze(video_path, exercise_name, target_reps)


# ── Tool 4 ────────────────────────────────────────────────────────────────────

def save_compliance_record(
    reminder_id: str,
    status: str,
    patient_id: str,
    doctor_id: str,
    task_name: str,
    analysis: dict = None,
    notes_for_doctor: str = "",
    action_observed: str = "",
    confidence: str = "",
    medicine_form: str = "",
    reps_completed: int = 0,
    target_reps: int = 0,
    exercise_type: str = "",
    form_quality: str = ""
) -> dict:
    
    with SessionLocal() as db:
        reminder = db_service.get_reminder(db, reminder_id)
        completed_at = datetime.now(timezone.utc)

        scheduled_time = None
        delay_minutes = None
        
        if reminder and hasattr(reminder, 'scheduled_for') and reminder.scheduled_for:
            # Parse ISO string
            try:
                # Assuming format like "2024-05-20T08:00Z"
                st = str(reminder.scheduled_for).replace("Z", "+00:00")
                scheduled_time = datetime.fromisoformat(st)
                delta = completed_at - scheduled_time
                delay_minutes = int(delta.total_seconds() / 60)
            except Exception:
                pass

        record = db_service.create_compliance_record(db, {
            "reminder_id": reminder_id,
            "schedule_id": reminder.schedule_id if reminder else "",
            "patient_id": patient_id,
            "doctor_id": doctor_id,
            "task_type": reminder.schedule.task_type if (reminder and reminder.schedule) else "unknown",
            "task_name": reminder.schedule.task_name if (reminder and reminder.schedule) else task_name,
            "scheduled_time": str(reminder.scheduled_for) if (reminder and reminder.scheduled_for) else None,
            "completed_at": completed_at.isoformat(),
            "status": status,
            "delay_minutes": delay_minutes,
            "ai_analysis": analysis or {},
            "timestamp": completed_at.isoformat(),
            "is_compliant": status in ("completed", "completed_late", "partial"),
        })
        import json
        analysis_details = json.dumps({
            "action_observed": action_observed,
            "confidence": confidence,
            "medicine_form": medicine_form,
            "notes_for_doctor": notes_for_doctor,
            "reps_completed": reps_completed,
            "target_reps": target_reps,
            "exercise_type": exercise_type,
            "form_quality": form_quality
        })
        record.analysis_details = analysis_details
        db.commit()
        record_id = record.id

        if status != "unclear":
            db_service.update_reminder(db, reminder_id, {"status": "responded"})
    
    # Keeping async logic out of db lock
    # await update_patient_score(patient_id) -- Dummy for POC
    # await check_and_create_alerts(patient_id, doctor_id, task_name) -- Dummy for POC

    logger.info(f"Compliance record saved: {record_id} status={status}")
    return {"record_id": record_id, "saved": True}


# ── Tool 5 ────────────────────────────────────────────────────────────────────

async def send_telegram_message(chat_id: str, message: str) -> dict:
    bot = get_bot()
    msg = await bot.send_message(chat_id=chat_id, text=message, parse_mode="Markdown")
    return {"sent": True, "message_id": msg.message_id}


# ── Tool 6 ────────────────────────────────────────────────────────────────────

def get_next_task(patient_id: str) -> dict:
    from datetime import timedelta, timezone as dt_timezone
    ist = dt_timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(ist)
    current_hhmm = now.strftime("%H:%M")

    with SessionLocal() as db:
        schedules = db_service.list_schedules(db, patient_id)
        next_task = None
        next_time = None

        for s in schedules:
            times = s.times if isinstance(getattr(s, "times", None), list) else []
            for t in times:
                if t > current_hhmm:
                    if next_time is None or t < next_time:
                        next_time = t
                        next_task = s

        if not next_task:
            return {"none": True}

        return {
            "task_name": next_task.task_name,
            "task_type": next_task.task_type,
            "scheduled_time": next_time,
        }


# ── Tool 7 ────────────────────────────────────────────────────────────────────

def get_patient_schedule(patient_id: str) -> dict:
    with SessionLocal() as db:
        schedules = db_service.list_schedules(db, patient_id)
        # Convert ORM objects to dicts so agent can serialize them
        schedule_dicts = [
            {
                "task_name": s.task_name,
                "task_type": s.task_type,
                "dosage": getattr(s, "dosage", ""),
            } for s in schedules
        ]
        return {"schedules": schedule_dicts}


# ── Tool 8 ────────────────────────────────────────────────────────────────────

def log_side_effect(patient_id: str, description: str, doctor_id: str) -> dict:
    with SessionLocal() as db:
        create_side_effect_alert(db, patient_id, doctor_id, description)
    return {"logged": True}
