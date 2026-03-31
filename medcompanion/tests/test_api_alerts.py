import pytest
from fastapi import status

def test_list_alerts(client, active_patient, db_session):
    from db.models import Alert
    
    # Create an alert
    alert = Alert(
        doctor_id="doctor-1",
        patient_id=active_patient.id,
        severity="high",
        type="side_effect",  # in Literal
        title="Dizziness",
        message="Patient reported dizziness after taking medication."
    )
    db_session.add(alert)
    db_session.commit()
    
    response = client.get("/api/alerts")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) >= 1
    assert data[0]["type"] == "side_effect"
    assert data[0]["doctor_id"] == "doctor-1"
