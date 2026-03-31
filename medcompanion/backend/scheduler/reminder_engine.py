"""
scheduler/reminder_engine.py
"""
import logging
from datetime import datetime, timezone, timedelta

from telegram import Bot

from config import get_settings
from db.database import SessionLocal
from services import crud as db_service
from db.models import Reminder
from bot.templates import reminder_medicine, reminder_exercise

logger = logging.getLogger(__name__)

def get_bot() -> Bot:
    return Bot(token=get_settings().telegram_bot_token)


def current_hhmm() -> str:
    # India Standard Time (UTC+5:30)
    ist = timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(ist)
    return now.strftime("%H:%M")


async def check_reminders() -> None:
    now_hhmm = current_hhmm()
    ist = timezone(timedelta(hours=5, minutes=30))
    today_str = datetime.now(ist).strftime("%Y-%m-%d")
    logger.info(f"Checking reminders at {now_hhmm} IST")

    with SessionLocal() as db:
        schedules = db_service.list_all_active_schedules(db)

        for schedule in schedules:
            times = schedule.times
            if isinstance(times, str):
                import json
                try:
                    times = json.loads(times)
                except:
                    times = []
            
            if not isinstance(times, list):
                continue
            if now_hhmm not in times:
                continue

            patient = db_service.get_patient(db, schedule.patient_id)
            if not patient or patient.status != "active":
                continue

            chat_id = patient.telegram_chat_id
            if not chat_id:
                logger.info(f"Patient {patient.id} not onboarded yet.")
                continue

            # Check if reminder already sent today
            already_sent = False
            rems = db.query(Reminder).filter(Reminder.schedule_id == schedule.id).all()
            for r in rems:
                st = r.scheduled_for
                if str(st).startswith(f"{today_str}T{now_hhmm}") and r.status in ("sent", "responded", "completed"):
                    already_sent = True
                    break

            if already_sent:
                continue

            # Build scheduled_time string ISO format
            scheduled_time = f"{today_str}T{now_hhmm}:00Z"

            reminder_data = {
                "schedule_id": schedule.id,
                "patient_id": patient.id,
                "doctor_id": patient.doctor_id,
                "task_type": schedule.task_type,
                "task_name": schedule.task_name,
                "scheduled_for": scheduled_time,
                "scheduled_time": scheduled_time, # Pydantic compat
                "status": "pending",
                "message_id": ""
            }
            # The schema for Reminder has schedule_id, patient_id, scheduled_for, status
            
            reminder = db_service.create_reminder(db, reminder_data)

            try:
                await _send_reminder_message(chat_id, schedule, reminder.id)
                db_service.update_reminder(db, reminder.id, {"status": "sent"})
                logger.info(f"Reminder sent to {patient.id} for {schedule.task_name}")
            except Exception as e:
                logger.error(f"Failed to send reminder for schedule {schedule.id}: {e}")


async def _send_reminder_message(chat_id: str, schedule, reminder_id: str) -> None:
    bot = get_bot()

    if schedule.task_type == "medicine":
        text = reminder_medicine(
            schedule.task_name, 
            schedule.dosage or "", 
            schedule.special_instructions or ""
        )
    else:
        text = reminder_exercise(
            schedule.task_name, 
            schedule.target_sets or 0, 
            schedule.target_reps or 0, 
            schedule.special_instructions or ""
        )

    await bot.send_message(chat_id=chat_id, text=text, parse_mode="Markdown")
