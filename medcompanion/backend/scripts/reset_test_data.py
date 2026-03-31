import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import sqlite3
import requests
import json
from datetime import datetime, timezone, timedelta

DB_PATH = r"D:\Work Code\Projects\Ai adhearence\medcompanion\medcompanion.db"
BASE_URL = "http://127.0.0.1:8000"
PATIENT_ID = "patient-1"

def reset_test_data():
    print(f"--- Resetting Test Data for Patient: {PATIENT_ID} ---")
    
    # 0. Verify patient exists
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    row = cursor.execute(
        "SELECT name, telegram_chat_id, status, doctor_id FROM patients WHERE id = ?", 
        (PATIENT_ID,)
    ).fetchone()
    
    if not row:
        print(f"ERROR: Patient {PATIENT_ID} not found!")
        conn.close()
        return
    
    print(f"Patient: {row[0]}, chat_id: {row[1]}, status: {row[2]}, doctor: {row[3]}")
    
    if row[2] != "active":
        print("WARNING: Patient not active — reminders won't fire!")
    if not row[1]:
        print("WARNING: No telegram_chat_id — bot can't message!")
    
    # 1. Clear old data
    try:
        reminders_deleted = cursor.execute(
            "DELETE FROM reminders WHERE patient_id = ?", (PATIENT_ID,)
        ).rowcount
        schedules_deleted = cursor.execute(
            "DELETE FROM schedules WHERE patient_id = ?", (PATIENT_ID,)
        ).rowcount
        compliance_deleted = cursor.execute(
            "DELETE FROM compliance_records WHERE patient_id = ?", (PATIENT_ID,)
        ).rowcount
        conn.commit()
        print(f"Cleared: {schedules_deleted} schedules, {reminders_deleted} reminders, {compliance_deleted} compliance records")
    except Exception as e:
        print(f"Error clearing DB: {e}")
        conn.rollback()
    finally:
        conn.close()

    # 2. Add fresh schedules
    ist = timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(ist)
    
    start_date = now.strftime("%Y-%m-%d")
    end_date = (now + timedelta(days=30)).strftime("%Y-%m-%d")
    
    t1 = (now + timedelta(minutes=2)).strftime("%H:%M")
    t2 = (now + timedelta(minutes=4)).strftime("%H:%M")
    t3 = (now + timedelta(minutes=6)).strftime("%H:%M")
    t4 = (now + timedelta(minutes=8)).strftime("%H:%M")
    t5 = (now + timedelta(minutes=10)).strftime("%H:%M")

    schedules = [
        {
            "task_type": "medicine",
            "task_name": "Test Medicine A",
            "dosage": "1 pill",
            "times": [t1],
            "frequency": "daily",
            "start_date": start_date,
            "end_date": end_date,
            "special_instructions": "Take for testing."
        },
        {
            "task_type": "exercise",
            "task_name": "Test Exercise B",
            "exercise_type": "squat",          # <-- ADD THIS for pipeline
            "target_sets": 1,
            "target_reps": 5,
            "times": [t2],
            "frequency": "daily",
            "start_date": start_date,
            "end_date": end_date,
            "special_instructions": "Do a quick test."
        },
        {
            "task_type": "medicine",
            "task_name": "Test Medicine C",
            "dosage": "1 drop",
            "times": [t3],
            "frequency": "daily",
            "start_date": start_date,
            "end_date": end_date,
            "special_instructions": "Testing."
        },
        {
            "task_type": "exercise",
            "task_name": "Test Exercise D",
            "exercise_type": "arm_raise",      # <-- ADD THIS for pipeline
            "target_sets": 1,
            "target_reps": 3,
            "times": [t4],
            "frequency": "daily",
            "start_date": start_date,
            "end_date": end_date,
            "special_instructions": "Testing."
        },
        {
            "task_type": "medicine",
            "task_name": "Test Medicine E",
            "dosage": "1 unit",
            "times": [t5],
            "frequency": "daily",
            "start_date": start_date,
            "end_date": end_date,
            "special_instructions": "Testing."
        }
    ]

    print(f"\nAdding schedules starting from {t1} IST...")
    
    for schedule in schedules:
        url = f"{BASE_URL}/api/patients/{PATIENT_ID}/schedules"
        response = requests.post(url, json=schedule)
        if response.status_code == 201:
            print(f"  [+] {schedule['task_name']} at {schedule['times'][0]}")
        else:
            print(f"  [-] FAILED: {schedule['task_name']} — {response.status_code}: {response.text[:100]}")
            
    print(f"\nDone! Reminders will fire at: {t1}, {t2}, {t3}, {t4}, {t5} IST")
    print("Make sure server is running: cd backend && python -m uvicorn main:app --host 0.0.0.0 --port 8000")

if __name__ == "__main__":
    reset_test_data()