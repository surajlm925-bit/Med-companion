"""
migrate_and_seed.py — Fix columns and seed test data for MedCompanion.
Run: python migrate_and_seed.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from db.database import engine, Base, SessionLocal
from db import models
from services import crud
from datetime import date, timedelta, datetime
import json

def migrate_and_seed():
    print("Dropping all tables to ensure schema sync...")
    Base.metadata.drop_all(bind=engine)
    print("Creating all tables...")
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        today = date.today()
        start = (today - timedelta(days=7)).isoformat()
        end = (today + timedelta(days=21)).isoformat()
        
        print("Seeding templates...")
        templates = [
            {'doctor_id':'doctor-1','task_type':'exercise','name':'Resistance Band Shoulder Stretch','description':'Gentle shoulder mobility exercise.','default_sets':3,'default_reps':12,'default_instructions':'Keep your back straight.'},
            {'doctor_id':'doctor-1','task_type':'exercise','name':'Seated Knee Extension','description':'Strengthens the quadriceps.','default_sets':3,'default_reps':15,'default_instructions':'Hold for 2 seconds at the top.'},
            {'doctor_id':'doctor-1','task_type':'exercise','name':'Deep Breathing Exercise','description':'Diaphragmatic breathing.','default_sets':1,'default_reps':10,'default_instructions':'Inhale for 4 counts, hold 4, exhale 6.'},
            {'doctor_id':'doctor-1','task_type':'general','name':'Blood Pressure Measurement','description':'Daily blood pressure monitoring.','default_instructions':'Sit quietly for 5 minutes before measuring.'},
        ]
        for t in templates:
            crud.create_task_template(db, t)

        print("Seeding patients...")
        # Fixed patient for dashboard
        p1 = crud.create_patient(db, {
            'id': '9f69c0b4-6ec1-4bf3-acf1-2d869dd5d147',
            'doctor_id':'doctor-1',
            'name':'asd',
            'age':23,
            'phone':'31231231',
            'condition':'Healthy',
            'notes':'Test patient'
        })
        crud.update_patient(db, p1.id, {'status':'active'})
        
        p2 = crud.create_patient(db, {
            'doctor_id':'doctor-1',
            'name':'Ravi Sharma',
            'age':58,
            'phone':'+91-9876543210',
            'condition':'Post-knee replacement rehabilitation',
            'notes':'Recovering well.',
            'overall_compliance_score':88.0
        })
        crud.update_patient(db, p2.id, {'status':'active'})

        print("Seeding schedules...")
        for s in [
            {'patient_id':p1.id,'task_type':'medicine','task_name':'Aspirin','dosage':'100mg','times':['08:00'],'frequency':'daily','start_date':start,'end_date':end},
            {'patient_id':p2.id,'task_type':'medicine','task_name':'Celecoxib 200mg','dosage':'1 capsule','times':['08:00','20:00'],'frequency':'daily','start_date':start,'end_date':end},
            {'patient_id':p2.id,'task_type':'exercise','task_name':'Seated Knee Extension','target_sets':3,'target_reps':15,'times':['09:00'],'frequency':'daily','start_date':start,'end_date':end},
        ]:
            crud.create_schedule(db, s)

        print("Seeding compliance records...")
        today_iso = datetime.now().date().isoformat()
        records = [
            {
                "patient_id": p1.id,
                "doctor_id": "doctor-1",
                "schedule_id": db.query(models.Schedule).filter(models.Schedule.patient_id == p1.id).first().id,
                "task_type": "medicine",
                "task_name": "Aspirin",
                "scheduled_time": f"{today_iso}T08:00:00",
                "status": "completed",
                "is_compliant": True,
                "timestamp": f"{today_iso}T08:05:00"
            }
        ]
        for r in records:
            crud.create_compliance_record(db, r)

        print("Seeding alerts...")
        crud.create_alert(db, {
            'doctor_id':'doctor-1',
            'patient_id':p1.id,
            'severity':'low',
            'type':'missed_task',
            'title':'Missed Task',
            'message':'Missed previous task yesterday.'
        })

        db.commit()
        print("\nSEED COMPLETE!")
    except Exception as e:
        print(f"Error during seeding: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    migrate_and_seed()
