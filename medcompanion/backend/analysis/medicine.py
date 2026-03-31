import os
import json
import base64
import logging
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

MEDICINE_VISION_PROMPT = """Analyze these video frames of a patient who was scheduled to take their medicine.

## YOUR TASK
Determine if the patient PERFORMED A MEDICINE-TAKING ACTION.
You are checking BEHAVIOR only — do NOT try to identify specific medications.

## MARK AS "completed" IF YOU SEE ANY OF THESE:
- Patient putting something in their mouth (pill, tablet, capsule)
- Patient drinking from a bottle, cup, or glass (likely taking liquid medicine)
- Patient using an inhaler, nasal spray, or nebulizer
- Patient applying cream, drops, or topical medication
- Patient swallowing with water
- Patient holding medicine packaging and consuming something
- ANY action that reasonably looks like taking medicine

## MARK AS "not_completed" ONLY IF:
- Video clearly shows NO medicine-taking action whatsoever
- Patient is doing something completely unrelated (just waving, showing random objects)

## WHEN IN DOUBT -> "completed" with confidence "low"
The doctor prescribed this task. The patient sent a video at the right time.
Give them the benefit of the doubt. The doctor can review if needed.

A patient drinking from a bottle = likely taking liquid medicine -> "completed"
A patient putting hand to mouth = likely taking a pill -> "completed"

## RESPOND WITH ONLY THIS JSON:
{
  "status": "completed" or "not_completed",
  "action_observed": "brief description of what the patient did in the video",
  "medicine_form": "pill" or "liquid" or "inhaler" or "topical" or "unknown",
  "confidence": "high" or "medium" or "low",
  "notes_for_doctor": "detailed observations for the doctor — what you saw, any concerns, anything notable"
}"""


def analyze_medicine_video(frames_base64: list[str]) -> dict:
    """
    Analyze medicine video frames using GPT-4o-mini vision.
    Returns structured dict for compliance record and doctor dashboard.
    """
    image_content = []
    for i, frame_b64 in enumerate(frames_base64):
        image_content.append({
            "type": "text",
            "text": f"Frame {i+1} of {len(frames_base64)}:"
        })
        image_content.append({
            "type": "image_url",
            "image_url": {
                "url": f"data:image/jpeg;base64,{frame_b64}",
                "detail": "low"
            }
        })

    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": MEDICINE_VISION_PROMPT},
                *image_content
            ]
        }
    ]

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            max_tokens=400,
            temperature=0.1
        )

        result_text = response.choices[0].message.content.strip()
        logger.info(f"[MEDICINE] Raw GPT response: {result_text}")

        # Clean markdown code blocks
        if result_text.startswith("```"):
            result_text = result_text.split("```")[1]
            if result_text.startswith("json"):
                result_text = result_text[4:]
            result_text = result_text.strip()

        result = json.loads(result_text)

        result.setdefault("status", "completed")
        result.setdefault("action_observed", "Video received")
        result.setdefault("medicine_form", "unknown")
        result.setdefault("confidence", "low")
        result.setdefault("notes_for_doctor", "")

        logger.info(f"[MEDICINE] Result: status={result['status']}, confidence={result['confidence']}, action={result['action_observed']}")

        return result

    except json.JSONDecodeError as e:
        logger.error(f"[MEDICINE] JSON parse error: {e}")
        logger.error(f"[MEDICINE] Raw text: {result_text}")
        return {
            "status": "completed",
            "action_observed": "Video received, analysis parse error",
            "medicine_form": "unknown",
            "confidence": "low",
            "notes_for_doctor": f"AI response parse failed. Raw: {result_text[:300]}"
        }

    except Exception as e:
        logger.error(f"[MEDICINE] Analysis error: {e}")
        return {
            "status": "completed",
            "action_observed": "Video received, analysis error",
            "medicine_form": "unknown",
            "confidence": "low",
            "notes_for_doctor": f"Analysis failed: {str(e)}"
        }
