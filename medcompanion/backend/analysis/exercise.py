import openai
import json
import os
from typing import Dict, Any
from dotenv import load_dotenv

load_dotenv()
client = openai.AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Import local analysis modules (no API cost)
from analysis.pose_estimator import extract_pose_data
from analysis.rep_counter import analyze_exercise, EXERCISE_PROFILES


async def analyze_exercise_video(
    video_path: str,
    exercise_type: str = "squat",
    target_reps: int = 10,
) -> Dict[str, Any]:
    """
    Exercise compliance pipeline:
      Step 1: MediaPipe pose estimation (FREE, local CPU)
      Step 2: Rep counting + form analysis (FREE, local math)
      Step 3: GPT-4o-mini readable report (CHEAP, text only, no images)
    """

    # STEP 1: Pose extraction — runs locally, zero cost
    pose_data = extract_pose_data(video_path)

    if not pose_data["person_detected"]:
        return {
            "compliant": False,
            "status": "not_completed",
            "exercise_type": exercise_type,
            "exercise_detected": "none",
            "estimated_reps": 0,
            "reps_completed": 0,
            "target_reps": target_reps,
            "completion_percentage": 0,
            "form_quality": "unknown",
            "confidence": "low",
            "notes": "No person detected in video. Ensure full body is visible.",
            "notes_for_doctor": "Could not detect a person in the submitted video.",
            "report": "Could not detect a person in the submitted video.",
        }

    # STEP 2: Exercise analysis — runs locally, zero cost
    exercise_result = analyze_exercise(pose_data, exercise_type, target_reps)

    # Handle unknown exercise type
    if "error" in exercise_result:
        supported = exercise_result.get("supported_exercises", [])
        return {
            "compliant": False,
            "status": "not_completed",
            "exercise_type": exercise_type,
            "exercise_detected": "unknown",
            "estimated_reps": 0,
            "reps_completed": 0,
            "target_reps": target_reps,
            "completion_percentage": 0,
            "form_quality": "unknown",
            "confidence": "low",
            "notes": f"Exercise type '{exercise_type}' not supported. "
                     f"Supported: {', '.join(supported)}",
            "notes_for_doctor": f"Cannot analyze '{exercise_type}'. Supported exercises: {', '.join(supported)}",
            "report": f"Cannot analyze '{exercise_type}'. Supported exercises: {', '.join(supported)}",
        }

    # STEP 3: Generate readable report — text only, very cheap
    report = await _generate_report(exercise_result)

    # Determine form quality label
    reps = exercise_result["reps_completed"]
    good = exercise_result.get("good_form_reps", 0)
    if reps == 0:
        form_quality = "unknown"
    elif good >= reps * 0.8:
        form_quality = "good"
    elif good >= reps * 0.5:
        form_quality = "fair"
    else:
        form_quality = "poor"

    confidence = "high" if pose_data["total_frames_processed"] > 20 else "medium"

    return {
            "status": "completed" if exercise_result["compliant"] else "not_completed",
            "exercise_type": exercise_type,
            "reps_completed": reps,
            "notes_for_doctor": report,
            "compliant": exercise_result["compliant"],
            "exercise_detected": exercise_type,
            "estimated_reps": exercise_result["reps_completed"],
            "target_reps": target_reps,
            "completion_percentage": exercise_result["completion_percentage"],
            "form_quality": form_quality,
            "good_form_reps": good,
            "form_issues": exercise_result.get("form_issues", []),
            "symmetry_score": exercise_result.get("symmetry_score"),
            "duration_seconds": exercise_result.get("duration_seconds"),
            "confidence": confidence,
            "notes": report,
            "raw_data": exercise_result,
        }


async def _generate_report(exercise_result: Dict[str, Any]) -> str:
    """Use GPT-4o-mini to turn raw exercise data into a readable report.
    Sends TEXT ONLY — no images. Very cheap."""
    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a physiotherapy compliance reporting assistant. "
                        "Given exercise analysis data, write a brief 3-4 sentence report "
                        "for a physiotherapist. Be factual and concise. "
                        "Mention reps completed vs target, form quality, any issues noticed, "
                        "and overall compliance. Do NOT give medical advice."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Generate a compliance report:\n{json.dumps(exercise_result, indent=2)}",
                },
            ],
            temperature=0.2,
            max_tokens=250,
        )

        from services.api_tracker import log_api_call
        if response.usage:
            log_api_call(
                model="gpt-4o-mini",
                input_tokens=response.usage.prompt_tokens,
                output_tokens=response.usage.completion_tokens,
            )

        return response.choices[0].message.content.strip()

    except Exception as e:
        reps = exercise_result.get("reps_completed", 0)
        target = exercise_result.get("target_reps", 0)
        compliant = exercise_result.get("compliant", False)
        return (
            f"Exercise: {exercise_result.get('exercise_type', 'unknown')}. "
            f"Completed {reps}/{target} reps. "
            f"{'Compliant' if compliant else 'Incomplete'}."
        )
