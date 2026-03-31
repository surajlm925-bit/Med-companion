import pytest
from fastapi import status
from unittest.mock import patch, AsyncMock, MagicMock
import json

def test_analyze_prescription_success(client):
    # Mock base64 image data
    payload = {
        "image_base64": "data:image/jpeg;base64,mOckData",
        "prompt_hint": "Extract meds"
    }
    
    mock_response = {
        "candidates": [{
            "content": {
                "parts": [{
                    "text": json.dumps({
                        "medications": [
                            {
                                "medicine_name": "Amoxicillin",
                                "dosage": "500mg",
                                "times": ["08:00", "20:00"],
                                "instructions": "After food"
                            }
                        ]
                    })
                }]
            }
        }]
    }
    
    with patch("httpx.AsyncClient.post") as mock_post:
        mock_post.return_value = MagicMock(status_code=200, json=lambda: mock_response)
        mock_post.return_value.raise_for_status = MagicMock()
        
        response = client.post("/api/agent/analyze-prescription", json=payload)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["medications"]) == 1
        assert data["medications"][0]["medicine_name"] == "Amoxicillin"

def test_analyze_prescription_missing_key(client):
    # Patch the settings object in the module where it's used
    with patch("api.agent.settings") as mock_settings:
        mock_settings.google_ai_api_key = ""
        response = client.post("/api/agent/analyze-prescription", json={"image_base64": "..."})
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert "API key not configured" in response.json()["detail"]

def test_side_effect_alert_creation(db_session, active_patient):
    from services.alert_engine import create_side_effect_alert
    from db.models import Alert
    
    create_side_effect_alert(db_session, active_patient.id, active_patient.doctor_id, "I feel dizzy")
    
    alert = db_session.query(Alert).filter(Alert.patient_id == active_patient.id).first()
    assert alert is not None
    assert alert.type == "side_effect"
    assert "dizzy" in alert.message
