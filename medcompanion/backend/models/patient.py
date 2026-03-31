"""
models/patient.py — Patient Pydantic models.
"""
from datetime import datetime
from typing import Literal, Optional, Union
from pydantic import BaseModel, ConfigDict


class PatientCreate(BaseModel):
    name: str
    age: Optional[int] = None
    phone: Optional[str] = None
    telegram_username: Optional[str] = None
    condition: Optional[str] = None
    notes: Optional[str] = ""
    doctor_id: Optional[str] = None


class PatientUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
    phone: Optional[str] = None
    condition: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[Literal["pending_onboarding", "active", "paused"]] = None


class Patient(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    age: Optional[int] = None
    phone: Optional[str] = None
    telegram_username: Optional[str] = None
    telegram_chat_id: Optional[str] = None
    doctor_id: str
    condition: Optional[str] = None
    notes: Optional[str] = ""
    status: Literal["pending_onboarding", "active", "paused"] = "pending_onboarding"
    onboarding_code: Optional[str] = None
    overall_compliance_score: Optional[float] = 0.0
    created_at: Optional[Union[datetime, str]] = None
