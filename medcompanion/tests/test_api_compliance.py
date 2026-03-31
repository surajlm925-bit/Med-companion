import pytest
from fastapi import status
from datetime import datetime, timezone

@pytest.fixture
def compliance_record(db_session, medication_schedule):
    from db.models import ComplianceRecord, Reminder
    
    reminder = Reminder(
        patient_id=medication_schedule.patient_id,
        schedule_id=medication_schedule.id,
        scheduled_for="2026-03-18T08:00:00Z",
        status="responded"
    )
    db_session.add(reminder)
    db_session.commit()
    
    record = ComplianceRecord(
        patient_id=medication_schedule.patient_id,
        schedule_id=medication_schedule.id,
        reminder_id=reminder.id,
        task_type="medicine",
        task_name="Morning Pill",
        status="completed",
        is_compliant=True,
        video_url="videos/test.mp4",
        timestamp=datetime.now(timezone.utc).isoformat()
    )
    db_session.add(record)
    db_session.commit()
    db_session.refresh(record)
    return record

def test_get_compliance_summary(client, compliance_record):
    patient_id = compliance_record.patient_id
    response = client.get(f"/api/patients/{patient_id}/compliance")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "patient" in data
    assert "records" in data
    assert len(data["records"]) >= 1
    assert data["records"][0]["status"] == "completed"

def test_update_compliance_override(client, compliance_record):
    record_id = compliance_record.id
    payload = {"status": "invalid"}
    response = client.put(f"/api/compliance/{record_id}/override", json=payload)
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["updated"] == True
    
    # Verify
    verify_resp = client.get(f"/api/patients/{compliance_record.patient_id}/compliance")
    records = verify_resp.json()["records"]
    assert any(r["id"] == record_id and r["doctor_override_status"] == "invalid" for r in records)

def test_add_doctor_notes(client, compliance_record):
    record_id = compliance_record.id
    payload = {"doctor_notes": "Patient took it late but confirmed."}
    response = client.put(f"/api/compliance/{record_id}/notes", json=payload)
    assert response.status_code == status.HTTP_200_OK
    
    # Verify
    verify_resp = client.get(f"/api/patients/{compliance_record.patient_id}/compliance")
    records = verify_resp.json()["records"]
    assert any(r["id"] == record_id and r["doctor_notes"] == "Patient took it late but confirmed." for r in records)
