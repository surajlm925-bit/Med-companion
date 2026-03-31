"""
bot/commands.py — /start, /help, /status Telegram command handlers.
"""
import logging

from telegram import Bot, Update

from config import get_settings
from db.database import SessionLocal
from services import crud as db_service
from bot.templates import welcome_message

logger = logging.getLogger(__name__)


def get_bot() -> Bot:
    return Bot(token=get_settings().telegram_bot_token)


async def handle_start(update: Update, args: list[str]) -> None:
    chat_id = str(update.message.chat_id)
    bot = get_bot()

    # 1. Check if this chat_id is ALREADY registered to ANY patient
    with SessionLocal() as db:
        existing_patient = db_service.get_patient_by_chat_id(db, chat_id)
        if existing_patient:
            await bot.send_message(
                chat_id=chat_id,
                text=f"Welcome back, *{existing_patient.name}*! You're already registered. I'll send your reminders here.",
                parse_mode="Markdown",
            )
            return

    # 2. If not registered, check if they provided a code
    if not args:
        await bot.send_message(
            chat_id=chat_id,
            text="👋 *Welcome to MedCompanion!*\n\nPlease use the link provided by your doctor to set up your reminders. If you have a code, send it as `/start CODE`.",
            parse_mode="Markdown",
        )
        return

    code = args[0].upper()
    
    with SessionLocal() as db:
        patient = db_service.get_patient_by_onboarding_code(db, code)

        if not patient:
            await bot.send_message(
                chat_id=chat_id,
                text="❌ That code doesn't look right. Please check the link your doctor sent you.",
            )
            return

        # If patient has a chat_id but it's DIFFERENT from this one (Security check)
        if patient.telegram_chat_id and patient.telegram_chat_id != chat_id:
             await bot.send_message(
                chat_id=chat_id,
                text="⚠️ This account is already linked to a different Telegram account.",
            )
             return

        # Success: Onboard the patient
        db_service.update_patient(db, patient.id, {
            "telegram_chat_id": chat_id,
            "status": "active",
        })

        await bot.send_message(
            chat_id=chat_id,
            text=welcome_message(patient.name),
            parse_mode="Markdown",
        )
        logger.info(f"Patient {patient.id} onboarded via Telegram chat {chat_id}")


async def handle_help(update: Update) -> None:
    bot = get_bot()
    await bot.send_message(
        chat_id=str(update.message.chat_id),
        text=(
            "🤝 *MedCompanion Help*\n\n"
            "I send reminders for your medicines and exercises.\n\n"
            "*What to do when you get a reminder:*\n"
            "1. Complete your medicine/exercise\n"
            "2. Record a short video\n"
            "3. Send the video here\n\n"
            "I'll confirm it and let your doctor know!\n\n"
            "*Commands:*\n"
            "/status — see today's tasks\n"
            "/help — show this message"
        ),
        parse_mode="Markdown",
    )


async def handle_status(update: Update) -> None:
    from datetime import datetime, timezone

    bot = get_bot()
    chat_id = str(update.message.chat_id)
    
    with SessionLocal() as db:
        patient = db_service.get_patient_by_chat_id(db, chat_id)

        if not patient:
            await bot.send_message(chat_id=chat_id, text="You are not registered yet. Use the link from your doctor.")
            return

        schedules = db_service.list_schedules(db, patient.id)
        if not schedules:
            await bot.send_message(chat_id=chat_id, text="No active schedules found.")
            return

        lines = ["📋 *Your active schedules:*\n"]
        for s in schedules:
            icon = "💊" if s.task_type == "medicine" else "🏃"
            times = ", ".join(s.times) if s.times else ""
            lines.append(f"{icon} *{s.task_name}* — {times}")

    await bot.send_message(
        chat_id=chat_id,
        text="\n".join(lines),
        parse_mode="Markdown",
    )
