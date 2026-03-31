"""
models/alert.py — Alert Pydantic models.
"""
from datetime import datetime
from typing import Literal, Optional, Union
from pydantic import BaseModel, ConfigDict


class Alert(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    doctor_id: str
    patient_id: str
    type: str
    severity: Literal["high", "medium", "low"]
    title: str
    message: str
    is_read: bool = False
    created_at: Optional[Union[datetime, str]] = None


class AlertCreate(BaseModel):
    doctor_id: str
    patient_id: str
    type: str
    severity: Literal["high", "medium", "low"]
    title: str
    message: str
