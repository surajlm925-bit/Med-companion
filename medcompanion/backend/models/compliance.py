"""
models/compliance.py — Compliance record Pydantic models.
"""
from datetime import datetime
from typing import Literal, Optional, Union
from pydantic import BaseModel, ConfigDict


class AIAnalysis(BaseModel):
    person_detected: bool
    action_detected: bool
    reps_completed: Optional[int] = None       # exercise only
    form_score: Optional[float] = None         # exercise only (0-100)
    form_feedback: Optional[str] = None        # exercise only
    confidence: float


class ComplianceRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    reminder_id: str
    schedule_id: str
    patient_id: str
    doctor_id: str
    task_type: str
    task_name: str
    scheduled_time: Union[datetime, str]
    completed_at: Optional[Union[datetime, str]] = None
    status: Literal["completed", "completed_late", "partial", "missed", "unclear", "invalid"]
    delay_minutes: Optional[int] = None
    ai_analysis: Optional[AIAnalysis] = None
    video_url: Optional[str] = None
    doctor_notes: Optional[str] = ""
    doctor_override_status: Optional[str] = None
    created_at: Optional[Union[datetime, str]] = None


class ComplianceOverrideUpdate(BaseModel):
    status: Literal["completed", "completed_late", "partial", "missed", "unclear", "invalid"]


class ComplianceNotesUpdate(BaseModel):
    doctor_notes: str
