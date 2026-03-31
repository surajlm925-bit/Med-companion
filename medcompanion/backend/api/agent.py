"""
api/agent.py — AI-powered agent endpoints.
Currently handles prescription image analysis using Google Gemini.
"""
import logging
import base64
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import openai

from config import get_settings
from services.api_tracker import log_api_call

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/agent", tags=["agent"])

settings = get_settings()
client = openai.AsyncOpenAI(api_key=settings.openai_api_key)


class PrescriptionAnalysisRequest(BaseModel):
    """Base64-encoded image string OR a file URL."""
    image_base64: Optional[str] = None
    prompt_hint: Optional[str] = "Extract all medications with dosage and suggested times."


class PrescriptionMedication(BaseModel):
    medicine_name: str
    dosage: str
    times: list[str]
    instructions: Optional[str] = None


class PrescriptionAnalysisResponse(BaseModel):
    medications: list[PrescriptionMedication]
    raw_text: str


PRESCRIPTION_PROMPT = """You are a medical AI assistant. Analyze this prescription image and extract a structured list of medications.

For EACH medication found, return a JSON object with:
- "medicine_name": name of the medication
- "dosage": dosage amount and unit (e.g., "10mg", "1 tablet")
- "times": an array of HH:MM strings for daily reminder times based on frequency instructions
  (e.g., "twice daily" → ["08:00", "20:00"], "once daily morning" → ["08:00"], "three times daily" → ["08:00", "13:00", "19:00"])
- "instructions": any special instructions (e.g. "take with food", "avoid sunlight")

Respond ONLY with a valid JSON object in this exact format:
{
  "medications": [
    { "medicine_name": "...", "dosage": "...", "times": ["HH:MM"], "instructions": "..." }
  ]
}

If no prescription is detected, return: {"medications": []}
"""


@router.post("/analyze-prescription", response_model=PrescriptionAnalysisResponse)
async def analyze_prescription(body: PrescriptionAnalysisRequest):
    """
    Uses OpenAI Vision to parse a prescription image and extract
    medication names, dosages, and suggested reminder times.
    """
    if not settings.openai_api_key:
        raise HTTPException(status_code=500, detail="AI API key not configured.")

    if not body.image_base64:
        raise HTTPException(status_code=400, detail="image_base64 is required.")

    # Detect image format from base64 header (data:image/jpeg;base64,...) or default to jpeg
    image_data = body.image_base64
    mime_type = "image/jpeg"
    if image_data.startswith("data:"):
        header, image_data = image_data.split(",", 1)
        mime_type = header.split(":")[1].split(";")[0]

    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": PRESCRIPTION_PROMPT
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{image_data}",
                                "detail": "low"
                            }
                        }
                    ]
                }
            ],
            temperature=0.1,
            max_tokens=1000,
        )

        if response.usage:
            log_api_call(
                model="gpt-4o-mini",
                input_tokens=response.usage.prompt_tokens,
                output_tokens=response.usage.completion_tokens,
            )

        raw_text = response.choices[0].message.content

        import json
        
        # Clean up response if wrapped in markdown code blocks
        clean_text = raw_text.strip()
        if clean_text.startswith("```"):
            clean_text = clean_text.split("\n", 1)[1]
            clean_text = clean_text.rsplit("```", 1)[0]
            clean_text = clean_text.strip()
            
        parsed = json.loads(clean_text)
        medications = [PrescriptionMedication(**m) for m in parsed.get("medications", [])]
        return PrescriptionAnalysisResponse(medications=medications, raw_text=raw_text)

    except Exception as e:
        logger.error(f"Prescription analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
