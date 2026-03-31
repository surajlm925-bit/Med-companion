"""
scheduler/followup_engine.py
"""
import logging

from telegram import Bot

from config import get_settings
from db.database import SessionLocal
from services import crud as db_service
from bot.templates import followup_message
from services.alert_engine import check_and_create_alerts

logger = logging.getLogger(__name__)


def get_bot() -> Bot:
    return Bot(token=get_settings().telegram_bot_token)


async def send_followup(reminder_id: str, action: str = "followup") -> None:
    with SessionLocal() as db:
        reminder = db_service.get_reminder(db, reminder_id)
        if not reminder:
            return

        if reminder.status in ("responded", "missed"):
            return

        patient = db_service.get_patient(db, reminder.patient_id)
        if not patient:
            return

        schedule = db_service.get_schedule(db, reminder.schedule_id) if hasattr(db_service, "get_schedule") else None
        
        # Note: follow_up count logic omitted as it requires schema changes. We will just send one followup for the POC.
        
        chat_id = patient.telegram_chat_id
        if action == "followup":
            await _send_followup_nudge(reminder, patient, chat_id, schedule)
        elif action == "missed":
            await _mark_as_missed(db, reminder, patient, schedule)


async def _send_followup_nudge(reminder, patient, chat_id: str, schedule) -> None:
    if not chat_id:
        return
    bot = get_bot()
    try:
        task_name = schedule.name if schedule else "your task"
        await bot.send_message(
            chat_id=chat_id,
            text=followup_message(task_name),
            parse_mode="Markdown",
        )
        logger.info(f"Follow-up sent for reminder {reminder.id}")
    except Exception as e:
        logger.error(f"Failed to send follow-up: {e}")


async def _mark_as_missed(db, reminder, patient, schedule) -> None:
    if reminder.status == "responded":
        return

    db_service.update_reminder(db, reminder.id, {"status": "missed"})

    record_data = {
        "reminder_id": reminder.id,
        "schedule_id": reminder.schedule_id,
        "patient_id": patient.id,
        "status": "missed",
    }
    db_service.create_compliance_record(db, record_data)

    # Note: Omitted complex score calculation. POC scores are 0.0 by default.

    logger.info(f"Reminder {reminder.id} marked as missed.")
