from fastapi import APIRouter, Depends, HTTPException
from db.database import get_db
from sqlalchemy.orm import Session
from services import crud
from scheduler.reminder_engine import _send_reminder_message
from scheduler.followup_engine import send_followup
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/dev", tags=["Dev Testing"])

@router.post("/trigger-reminder/{schedule_id}")
async def dev_trigger_reminder(schedule_id: str, db: Session = Depends(get_db)):
    """Immediately trigger a reminder for a specific schedule, bypassing the clock."""
    from db import models
    schedule = db.query(models.Schedule).filter(models.Schedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")
        
    patient = crud.get_patient(db, schedule.patient_id)
    if not patient or not patient.telegram_chat_id:
        raise HTTPException(status_code=400, detail="Patient not onboarded with Telegram")

    scheduled_time = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:00:00Z")
    
    # 1. Create the pending reminder record
    reminder_data = {
        "schedule_id": schedule.id,
        "patient_id": patient.id,
        "scheduled_for": scheduled_time,
        "status": "pending",
        "message_id": ""
    }
    reminder = crud.create_reminder(db, reminder_data)
    
    # 2. Send the Telegram message
    try:
        await _send_reminder_message(patient.telegram_chat_id, schedule, reminder.id)
        crud.update_reminder(db, reminder.id, {"status": "sent"})
        return {"ok": True, "message": f"Reminder {reminder.id} sent successfully!"}
    except Exception as e:
        logger.error(f"Dev test reminder failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/trigger-followup/{reminder_id}")
async def dev_trigger_followup(reminder_id: str):
    """Immediately trigger the 30-minute nudge for a reminder."""
    await send_followup(reminder_id, "followup")
    return {"ok": True, "message": "Follow-up triggered."}


@router.post("/trigger-missed/{reminder_id}")
async def dev_trigger_missed(reminder_id: str):
    """Immediately trigger the 3-hour missed task logic for a reminder."""
    await send_followup(reminder_id, "missed")
    return {"ok": True, "message": "Missed logic triggered."}
