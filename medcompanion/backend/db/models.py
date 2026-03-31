from sqlalchemy import Column, String, Integer, Float, Boolean, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime, timezone
from .database import Base

def generate_uuid():
    return str(uuid.uuid4())

def utc_now():
    return datetime.now(timezone.utc).isoformat()

class Patient(Base):
    __tablename__ = "patients"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    doctor_id = Column(String, index=True, nullable=False)
    name = Column(String, nullable=False)
    age = Column(Integer)
    phone = Column(String)
    telegram_username = Column(String)
    condition = Column(String)
    notes = Column(Text)
    status = Column(String, default="pending_onboarding") # pending_onboarding, active, paused
    overall_compliance_score = Column(Float, default=0.0)
    onboarding_code = Column(String, unique=True, index=True)
    telegram_chat_id = Column(String, index=True)
    created_at = Column(String, default=utc_now)
    updated_at = Column(String, default=utc_now, onupdate=utc_now)

    schedules = relationship("Schedule", back_populates="patient", cascade="all, delete-orphan")
    reminders = relationship("Reminder", back_populates="patient", cascade="all, delete-orphan")
    compliance_records = relationship("ComplianceRecord", back_populates="patient", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="patient", cascade="all, delete-orphan")

class Schedule(Base):
    __tablename__ = "schedules"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    patient_id = Column(String, ForeignKey("patients.id"), nullable=False, index=True)
    task_template_id = Column(String, ForeignKey("task_templates.id"), nullable=True)  # optional link to library
    task_type = Column(String, nullable=False) # 'medicine' | 'exercise'
    task_name = Column(String, nullable=False)
    times = Column(JSON, nullable=False)      # List of strings e.g., ["08:00", "20:00"]
    frequency = Column(String, nullable=False) # e.g., 'daily'
    start_date = Column(String)
    end_date = Column(String)
    is_active = Column(Boolean, default=True)
    
    # Medicine specifics
    dosage = Column(String)
    special_instructions = Column(String)
    
    # Exercise specifics
    target_sets = Column(Integer)
    target_reps = Column(Integer)
    instruction_video_url = Column(String)
    target_joints = Column(JSON) # Stored as JSON string list
    
    created_at = Column(String, default=utc_now)
    updated_at = Column(String, default=utc_now, onupdate=utc_now)

    patient = relationship("Patient", back_populates="schedules")
    reminders = relationship("Reminder", back_populates="schedule", cascade="all, delete-orphan")

class TaskTemplate(Base):
    """A reusable exercise or task template in the doctor's library."""
    __tablename__ = "task_templates"

    id = Column(String, primary_key=True, default=generate_uuid)
    doctor_id = Column(String, index=True, nullable=False)
    task_type = Column(String, nullable=False)  # 'exercise' | 'general'
    name = Column(String, nullable=False)
    description = Column(Text)
    video_filename = Column(String)  # Stored in /uploads/task_videos/
    default_sets = Column(Integer)
    default_reps = Column(Integer)
    default_instructions = Column(Text)
    # --- back exercise columns ---
    instruction_video_url = Column(String)
    exercise_category = Column(String)       # e.g. "back"
    analysis_profile = Column(String)        # e.g. "glute_bridge"
    patient_cue = Column(Text)
    doctor_notes = Column(Text)
    target_joints = Column(JSON)             # e.g. ["hip", "lumbar"]
    recording_instructions = Column(Text)    # NEW: Specific instructions for AI analysis
    # ---
    created_at = Column(String, default=utc_now)
    updated_at = Column(String, default=utc_now, onupdate=utc_now)

class Reminder(Base):
    __tablename__ = "reminders"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    patient_id = Column(String, ForeignKey("patients.id"), nullable=False, index=True)
    schedule_id = Column(String, ForeignKey("schedules.id"), nullable=False, index=True)
    doctor_id = Column(String, index=True) 
    
    task_type = Column(String)
    task_name = Column(String)
    scheduled_for = Column(String, nullable=False) # ISO timestamp
    scheduled_time = Column(String) # For Pydantic compat if needed
    sent_at = Column(String)
    
    status = Column(String, nullable=False, default="pending") # pending, sent, completed, missed, failed
    message_id = Column(String)
    followup_count = Column(Integer, default=0)
    video_gcs_url = Column(String)
    compliance_record_id = Column(String)
    
    created_at = Column(String, default=utc_now)
    updated_at = Column(String, default=utc_now, onupdate=utc_now)

    patient = relationship("Patient", back_populates="reminders")
    schedule = relationship("Schedule", back_populates="reminders")
    compliance_record = relationship("ComplianceRecord", back_populates="reminder", uselist=False)

class ComplianceRecord(Base):
    __tablename__ = "compliance_records"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    patient_id = Column(String, ForeignKey("patients.id"), nullable=False, index=True)
    schedule_id = Column(String, ForeignKey("schedules.id"), nullable=False, index=True)
    reminder_id = Column(String, ForeignKey("reminders.id"), index=True)
    doctor_id = Column(String, index=True)
    
    task_type = Column(String)
    task_name = Column(String)
    scheduled_time = Column(String)
    completed_at = Column(String)
    recording_instructions = Column(Text)    # NEW: Preserved instructions for review
    status = Column(String) # completed, completed_late, partial, missed, unclear, invalid
    delay_minutes = Column(Integer)
    video_url = Column(String) # local URI
    timestamp = Column(String, default=utc_now)
    
    is_compliant = Column(Boolean, default=False)
    
    # AI Analysis stored as JSON
    ai_analysis = Column(JSON)
    analysis_details = Column(Text, nullable=True)
    
    # Doctor override
    doctor_override = Column(Boolean)
    doctor_override_status = Column(String)
    doctor_notes = Column(Text, default="")
    
    created_at = Column(String, default=utc_now)

    patient = relationship("Patient", back_populates="compliance_records")
    reminder = relationship("Reminder", back_populates="compliance_record")

class Alert(Base):
    __tablename__ = "alerts"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    doctor_id = Column(String, index=True, nullable=False)
    patient_id = Column(String, ForeignKey("patients.id"), nullable=False, index=True)
    severity = Column(String, nullable=False) # low, medium, high
    type = Column(String, nullable=False) # missed_task, low_compliance, side_effect
    title = Column(String, nullable=False)
    message = Column(String, nullable=False)
    is_read = Column(Boolean, default=False)
    created_at = Column(String, default=utc_now)

    patient = relationship("Patient", back_populates="alerts")
