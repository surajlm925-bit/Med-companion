import pytest
from unittest.mock import patch, AsyncMock
from datetime import datetime, timezone

from scheduler.reminder_engine import check_reminders
from db.models import Reminder

@pytest.mark.asyncio
async def test_check_reminders_triggers_sent(db_session, medication_schedule):
    # Mock current time to match the schedule
    mock_now = datetime(2026, 3, 18, 8, 0, tzinfo=timezone.utc)
    
    with patch("scheduler.reminder_engine.current_hhmm", return_value="08:00"), \
         patch("scheduler.reminder_engine.datetime") as mock_datetime, \
         patch("scheduler.reminder_engine.SessionLocal", return_value=db_session), \
         patch("scheduler.reminder_engine._send_reminder_message", new_callable=AsyncMock) as mock_send:
        
        # We need to mock datetime.now() specifically
        mock_datetime.now.return_value = mock_now
        
        await check_reminders()
        
        # Verify reminder was created
        reminder = db_session.query(Reminder).filter(Reminder.schedule_id == medication_schedule.id).first()
        assert reminder is not None
        assert reminder.status == "sent"
        
        # Verify message was "sent"
        mock_send.assert_called_once()
        args, kwargs = mock_send.call_args
        assert args[0] == "123456789" # chat_id
        assert args[1].task_name == "Morning Pill"

@pytest.mark.asyncio
async def test_check_reminders_ignores_already_sent(db_session, medication_schedule):
    # Pre-create a "sent" reminder for today
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    existing_reminder = Reminder(
        schedule_id=medication_schedule.id,
        patient_id=medication_schedule.patient_id,
        scheduled_for=f"{today_str}T08:00:00Z",
        status="sent"
    )
    db_session.add(existing_reminder)
    db_session.commit()
    
    with patch("scheduler.reminder_engine.current_hhmm", return_value="08:00"), \
         patch("scheduler.reminder_engine.SessionLocal", return_value=db_session), \
         patch("scheduler.reminder_engine._send_reminder_message", new_callable=AsyncMock) as mock_send:
        
        await check_reminders()
        
        # Verify no NEW reminder was created (only 1 exists)
        reminders = db_session.query(Reminder).filter(Reminder.schedule_id == medication_schedule.id).all()
        assert len(reminders) == 1
        
        # Verify message was NOT sent again
        mock_send.assert_not_called()
