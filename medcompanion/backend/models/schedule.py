"""
models/schedule.py — Schedule Pydantic models.
"""
from datetime import date, datetime
from typing import List, Literal, Optional, Union
from pydantic import BaseModel, ConfigDict, field_validator


class ScheduleCreate(BaseModel):
    task_type: Literal["medicine", "exercise"]
    task_name: str
    task_template_id: Optional[str] = None
    # Medicine fields
    dosage: Optional[str] = None
    # Exercise fields
    target_sets: Optional[int] = None
    target_reps: Optional[int] = None
    instruction_video_url: Optional[str] = None
    # Common
    special_instructions: Optional[str] = None
    frequency: Literal["daily"] = "daily"
    times: List[str]          # e.g. ["08:00", "20:00"]
    start_date: Optional[Union[date, str]] = None
    end_date: Optional[Union[date, str]] = None

    @field_validator("task_name")
    @classmethod
    def task_name_min_length(cls, v: str) -> str:
        if len(v.strip()) < 3:
            raise ValueError("Task name must be at least 3 characters")
        return v.strip()


class Schedule(ScheduleCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    is_active: bool = True
    created_at: Optional[Union[datetime, str]] = None
