"""
models/reminder.py — Reminder Pydantic models.
"""
from datetime import datetime
from typing import Literal, Optional, Union
from pydantic import BaseModel, ConfigDict


class Reminder(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    schedule_id: str
    patient_id: str
    doctor_id: str
    task_type: str
    task_name: str
    scheduled_time: Union[datetime, str]
    sent_at: Optional[Union[datetime, str]] = None
    status: Literal["pending", "sent", "responded", "completed", "missed"] = "pending"
    followup_count: int = 0
    video_gcs_url: Optional[str] = None
    compliance_record_id: Optional[str] = None
    created_at: Optional[Union[datetime, str]] = None
