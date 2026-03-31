import pytest
from fastapi import status
from datetime import date, timedelta

def test_create_schedule_medicine(client):
    # Create a patient first
    p_resp = client.post("/api/patients", json={
        "name": "Schedules Patient",
        "age": 30,
        "phone": "555",
        "condition": "Test"
    })
    patient_id = p_resp.json()["id"]
    
    today = date.today()
    next_week = today + timedelta(days=7)
    
    payload = {
        "task_type": "medicine",
        "task_name": "Aspirin",
        "dosage": "100mg",
        "times": ["08:00", "20:00"],
        "frequency": "daily",
        "start_date": today.isoformat(),
        "end_date": next_week.isoformat(),
        "special_instructions": "Take with water"
    }
    
    response = client.post(f"/api/patients/{patient_id}/schedules", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["task_name"] == "Aspirin"
    assert data["task_type"] == "medicine"
    assert data["dosage"] == "100mg"
    assert "id" in data

def test_list_schedules(client):
    # Create patient and two schedules
    p_resp = client.post("/api/patients", json={
        "name": "List Schedule Patient",
        "age": 35,
        "phone": "444",
        "condition": "Test"
    })
    patient_id = p_resp.json()["id"]
    
    today = date.today().isoformat()
    
    client.post(f"/api/patients/{patient_id}/schedules", json={
        "task_type": "medicine",
        "task_name": "Meds A",
        "times": ["08:00"],
        "frequency": "daily",
        "start_date": today,
        "end_date": today
    })
    client.post(f"/api/patients/{patient_id}/schedules", json={
        "task_type": "exercise",
        "task_name": "Stretch B",
        "times": ["10:00"],
        "frequency": "daily",
        "start_date": today,
        "end_date": today
    })
    
    response = client.get(f"/api/patients/{patient_id}/schedules")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 2
    names = [s["task_name"] for s in data]
    assert "Meds A" in names
    assert "Stretch B" in names

def test_delete_schedule(client):
    p_resp = client.post("/api/patients", json={
        "name": "Delete Schedule Patient",
        "age": 40,
        "phone": "333",
        "condition": "Test"
    })
    patient_id = p_resp.json()["id"]
    today = date.today().isoformat()
    
    s_resp = client.post(f"/api/patients/{patient_id}/schedules", json={
        "task_type": "medicine",
        "task_name": "Temp Med",
        "times": ["08:00"],
        "frequency": "daily",
        "start_date": today,
        "end_date": today
    })
    schedule_id = s_resp.json()["id"]
    
    response = client.delete(f"/api/schedules/{schedule_id}")
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["deleted"] == True
    
    # Verify it's gone from patient list
    list_resp = client.get(f"/api/patients/{patient_id}/schedules")
    assert not any(s["id"] == schedule_id for s in list_resp.json())
