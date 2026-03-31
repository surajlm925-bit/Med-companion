import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from db.database import engine, Base
from db import models
from services import crud as db_service
from db.database import SessionLocal

def reset_db():
    print("Dropping all tables...")
    Base.metadata.drop_all(bind=engine)
    print("Creating all tables...")
    Base.metadata.create_all(bind=engine)
    
    print("Seeding initial data...")
    db = SessionLocal()
    try:
        # Create a doctor-1 patient
        patient_id = "9f69c0b4-6ec1-4bf3-acf1-2d869dd5d147"
        patient_data = {
            "id": patient_id,
            "doctor_id": "doctor-1",
            "name": "asd",
            "age": 23,
            "phone": "31231231",
            "condition": "Healthy",
            "notes": "Test patient",
            "status": "active"
        }
        db_service.create_patient(db, patient_data)
        print(f"Created patient: {patient_data['name']} (ID: {patient_id})")
        
    finally:
        db.close()
    
    print("Database reset and seeded successfully.")

if __name__ == "__main__":
    reset_db()
