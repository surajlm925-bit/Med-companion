"""
bot/handler.py — Telegram webhook handler.
"""
import logging

from telegram import Bot, Update

from config import get_settings
from db.database import SessionLocal
from services import crud as db_service
from services.storage import upload_video_bytes
from bot.commands import handle_start, handle_help, handle_status
from bot.templates import side_effect_received, unknown_message

logger = logging.getLogger(__name__)

SIDE_EFFECT_KEYWORDS = [
    "side effect", "nausea", "dizzy", "dizziness", "pain", "headache",
    "vomiting", "rash", "allergic", "reaction", "unwell", "sick",
]


def get_bot() -> Bot:
    return Bot(token=get_settings().telegram_bot_token)


async def handle_telegram_webhook(data: dict) -> None:
    logger.info(f"Processing webhook data: {data}")
    try:
        if not data:
            logger.warning("Received empty webhook data.")
            return

        update = Update.de_json(data, get_bot())
        if not update:
            logger.error("Update.de_json returned None.")
            return
            
    except Exception as e:
        logger.error(f"Failed to parse Telegram update: {e}")
        return

    if not update.message:
        logger.info("Update contains no message (likely a callback or edited message).")
        return

    message = update.message

    if message.text and message.text.startswith("/"):
        parts = message.text.split()
        command = parts[0].lower().lstrip("/").split("@")[0]
        args = parts[1:]

        if command == "start":
            await handle_start(update, args)
        elif command == "help":
            await handle_help(update)
        elif command == "status":
            await handle_status(update)
        return

    if message.video or message.document:
        await _handle_video(update)
        return

    if message.text:
        await _handle_text(update)


async def _handle_video(update: Update) -> None:
    message = update.message
    chat_id = str(message.chat_id)
    bot = get_bot()

    with SessionLocal() as db:
        patient = db_service.get_patient_by_chat_id(db, chat_id)
        if not patient:
            await bot.send_message(chat_id=chat_id, text="Please register first using the link from your doctor.")
            return

        patient_id = patient.id

    try:
        file_obj = message.video or message.document
        tg_file = await bot.get_file(file_obj.file_id)
        video_bytes = bytes(await tg_file.download_as_bytearray())

        blob_path = f"{patient_id}/{file_obj.file_id}.mp4"
        local_uri = await upload_video_bytes(video_bytes, blob_path)

        # 1. Determine task type + exercise routing from the pending reminder's schedule
        task_type = None
        exercise_name = "exercise"
        analysis_profile = None
        target_reps = 10
        schedule_id = ""
        reminder_id = "no-reminder"
        from db import models
        with SessionLocal() as db:
            reminder = db_service.get_pending_reminder_for_patient(db, patient_id)
            if reminder:
                reminder_id = reminder.id
                schedule = db.query(models.Schedule).filter(models.Schedule.id == reminder.schedule_id).first()
                if schedule:
                    schedule_id = schedule.id
                    task_type = schedule.task_type
                    target_reps = schedule.target_reps or 10
                    exercise_name = schedule.task_name or "exercise"

                    # Look up task template for exercise routing
                    if schedule.task_template_id:
                        template = db.query(models.TaskTemplate).filter(
                            models.TaskTemplate.id == schedule.task_template_id
                        ).first()
                        if template:
                            if template.exercise_category:
                                analysis_profile = template.analysis_profile
                            # Use template name for exercise if available
                            if template.name:
                                exercise_name = template.name

        # If no reminder or no schedule, reject the video
        if not task_type:
            logger.warning(f"[HANDLER] No pending reminder with schedule for patient {patient_id} — rejecting video")
            await bot.send_message(chat_id=chat_id, text="I don't have a pending task for you right now. Please wait for a reminder before sending a video.")
            return

        logger.info(f"[HANDLER] Routing video: task_type={task_type}, exercise_name={exercise_name}, analysis_profile={analysis_profile}, reminder_id={reminder_id}")

        # 2. Call appropriate pipeline
        if task_type == "medicine":
            from agent.video_pipeline import process_medicine_video
            await process_medicine_video(patient_id, chat_id, local_uri)
        elif analysis_profile:
            # Back exercise or exercise with a known analysis profile
            from agent.video_pipeline import process_back_exercise_video
            await process_back_exercise_video(
                patient_id, chat_id, local_uri,
                exercise_type=analysis_profile,
                target_reps=target_reps,
            )
        else:
            # General exercise — pass exercise_name + target_reps so rep counter can match
            from agent.video_pipeline import process_exercise_video
            await process_exercise_video(
                patient_id, chat_id, local_uri,
                exercise_name=exercise_name,
                target_reps=target_reps,
            )

    except Exception as e:
        logger.error(f"Video handling error for patient {patient_id}: {e}", exc_info=True)
        # Save a failed compliance record for manual review — do NOT mark reminder as done
        try:
            from datetime import datetime, timezone
            with SessionLocal() as db:
                db_service.create_compliance_record(db, {
                    "reminder_id": reminder_id if 'reminder_id' in dir() else "no-reminder",
                    "schedule_id": schedule_id if 'schedule_id' in dir() else "",
                    "patient_id": patient_id,
                    "doctor_id": "doctor-1",
                    "task_type": task_type if 'task_type' in dir() else "unknown",
                    "task_name": exercise_name if 'exercise_name' in dir() else "Task",
                    "status": "failed",
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "is_compliant": False,
                    "ai_analysis": {"error": str(e)},
                })
            logger.info(f"Saved fallback failed compliance record — reminder stays pending")
        except Exception as inner:
            logger.error(f"Failed to save fallback compliance record: {inner}")
        await bot.send_message(chat_id=chat_id, text="Sorry, I had trouble processing your video. Your doctor has been notified. Please try sending it again.")


async def _handle_text(update: Update) -> None:
    from agent.root_agent import run_agent
    from services.alert_engine import create_side_effect_alert

    message = update.message
    chat_id = str(message.chat_id)
    text = message.text.lower()
    bot = get_bot()

    with SessionLocal() as db:
        patient = db_service.get_patient_by_chat_id(db, chat_id)
        if not patient:
            await bot.send_message(chat_id=chat_id, text="Please register first using the link from your doctor.")
            return

        patient_id = patient.id
        doctor_id = patient.doctor_id

    if any(kw in text for kw in SIDE_EFFECT_KEYWORDS):
        with SessionLocal() as db:
            create_side_effect_alert(db, patient_id, doctor_id, f"Patient reported: {message.text}")
        await bot.send_message(
            chat_id=chat_id,
            text=side_effect_received(),
        )
        return

    try:
        agent_input = (
            f"Patient {patient_id} sent a text message: '{message.text}'. "
            f"Telegram chat_id: {chat_id}."
        )
        result = await run_agent(agent_input)
        if result == "ERROR_QUOTA_EXHAUSTED":
            await bot.send_message(
                chat_id=chat_id,
                text="The system is currently busy or reached its daily limit. Please try again later. 🙏"
            )
            return
    except Exception as e:
        # Avoid crashing completely over one bad chat message
        logger.error(f"Agent error for patient {patient_id}: {e}")
        await bot.send_message(chat_id=chat_id, text=unknown_message())
