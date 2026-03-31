import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from dotenv import load_dotenv
load_dotenv()
from db.database import SessionLocal, engine, Base
from db import models
from datetime import datetime, timedelta
import uuid

Base.metadata.create_all(bind=engine)
db = SessionLocal()

# Create test patient
patient = models.Patient(
    id="patient-1",
    name="Suraj",
    telegram_chat_id="5185248767",
    doctor_id="doctor-1",
    onboarding_code="TEST123",
    status="active",
    created_at=datetime.utcnow()
)
db.merge(patient)

# Create a medicine schedule - daily at a time a few minutes from now
from zoneinfo import ZoneInfo
now_ist = datetime.now(ZoneInfo("Asia/Kolkata"))
schedule_time = (now_ist + timedelta(minutes=3)).strftime("%H:%M")

med_schedule = models.Schedule(
    id="sched-med-1",
    patient_id="patient-1",
    task_type="medicine",
    task_name="Morning Medicine",
    times=[schedule_time],
    frequency="daily",
    is_active=True,
    created_at=datetime.utcnow()
)
db.merge(med_schedule)

db.commit()
print(f"Test data seeded.")
print(f"Patient: Suraj (chat_id: 5185248767)")
print(f"Medicine schedule: {schedule_time} IST (about 3 minutes from now)")
print(f"Start the server and wait for the reminder!")

db.close()
