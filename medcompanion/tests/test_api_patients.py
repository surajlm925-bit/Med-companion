import pytest
from fastapi import status

def test_create_patient(client):
    payload = {
        "name": "John Doe",
        "age": 45,
        "phone": "+1234567890",
        "condition": "Hypertension",
        "notes": "Takes medication in the morning",
        "telegram_username": "johndoe_tg"
    }
    response = client.post("/api/patients", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["name"] == payload["name"]
    assert data["age"] == payload["age"]
    assert data["doctor_id"] == "doctor-1"
    assert "id" in data
    assert "onboarding_code" in data

def test_list_patients(client):
    # Create two patients
    client.post("/api/patients", json={
        "name": "Patient One",
        "age": 30,
        "phone": "111",
        "condition": "Cond 1"
    })
    client.post("/api/patients", json={
        "name": "Patient Two",
        "age": 40,
        "phone": "222",
        "condition": "Cond 2"
    })
    
    response = client.get("/api/patients")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) >= 2
    names = [p["name"] for p in data]
    assert "Patient One" in names
    assert "Patient Two" in names

def test_get_patient_details(client):
    # Create a patient
    create_resp = client.post("/api/patients", json={
        "name": "Detail Patient",
        "age": 50,
        "phone": "555",
        "condition": "Test Condition"
    })
    patient_id = create_resp.json()["id"]
    
    response = client.get(f"/api/patients/{patient_id}")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["id"] == patient_id
    assert data["name"] == "Detail Patient"

def test_update_patient(client):
    # Create a patient
    create_resp = client.post("/api/patients", json={
        "name": "Update Me",
        "age": 25,
        "phone": "999",
        "condition": "Old"
    })
    patient_id = create_resp.json()["id"]
    
    # Update
    update_payload = {"name": "Updated Name", "age": 26}
    response = client.put(f"/api/patients/{patient_id}", json=update_payload)
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["updated"] == True
    
    # Verify
    verify_resp = client.get(f"/api/patients/{patient_id}")
    data = verify_resp.json()
    assert data["name"] == "Updated Name"
    assert data["age"] == 26

def test_delete_patient(client, active_patient, medication_schedule, db_session):
    from db.models import Reminder, ComplianceRecord, Alert, Schedule
    
    # Pre-add some data to verify cascade
    reminder = Reminder(patient_id=active_patient.id, schedule_id=medication_schedule.id, scheduled_for="2026-03-18T10:00:00Z")
    db_session.add(reminder)
    db_session.commit()
    db_session.refresh(reminder)
    
    record = ComplianceRecord(patient_id=active_patient.id, schedule_id=medication_schedule.id, reminder_id=reminder.id, status="completed")
    db_session.add(record)
    
    alert = Alert(patient_id=active_patient.id, doctor_id="doctor-1", severity="low", type="missed", title="Test", message="Test")
    db_session.add(alert)
    db_session.commit()

    # Delete
    response = client.delete(f"/api/patients/{active_patient.id}")
    assert response.status_code == status.HTTP_204_NO_CONTENT
    
    # Verify everything is gone
    db_session.expire_all() # Ensure we get fresh data
    assert db_session.query(Schedule).filter(Schedule.patient_id == active_patient.id).count() == 0
    assert db_session.query(Reminder).filter(Reminder.patient_id == active_patient.id).count() == 0
    assert db_session.query(ComplianceRecord).filter(ComplianceRecord.patient_id == active_patient.id).count() == 0
    assert db_session.query(Alert).filter(Alert.patient_id == active_patient.id).count() == 0
