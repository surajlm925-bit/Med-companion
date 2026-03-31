"""
BackExerciseAnalyzer — Specialized analysis for back rehabilitation exercises.

Architecture:
- MediaPipe pose data (from existing pose_estimator.py) -> free, local
- Profile-specific rep/hold/prone-fallback logic -> free, local
- 1x GPT-4o-mini TEXT call per video -> cheap, no frames
- Prone exercises (childs_pose, mckenzie_press_up) -> 1 frame GPT vision ONLY
  when MediaPipe confidence is low (face-down detection unreliable)
"""
import json
import logging
import os
import statistics
from typing import Any, Dict, List, Optional

import openai
from dotenv import load_dotenv

from analysis.pose_estimator import extract_pose_data
from analysis.frames import extract_n_frames
from services.api_tracker import log_api_call

load_dotenv()

logger = logging.getLogger(__name__)

_client: Optional[openai.AsyncOpenAI] = None


def _get_client() -> openai.AsyncOpenAI:
    """Lazy-init AsyncOpenAI client."""
    global _client
    if _client is None:
        _client = openai.AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    return _client

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Plain-English error messages shown to patients in Telegram
# ---------------------------------------------------------------------------
FORM_ERROR_MESSAGES: Dict[str, str] = {
    "insufficient_tilt": "try to press your lower back more firmly into the floor",
    "limited_range": "aim for a bigger movement - both the arch and the dip",
    "only_lumbar": "try to move your whole spine, not just your lower back",
    "hip_flexion_under_90": "pull your knee closer to your chest for a deeper stretch",
    "early_descent": "hold the top position for a moment before lowering slowly",
    "hip_drop": "keep your hips level - don't let one side sag",
    "lumbar_hyperextension": "avoid arching your lower back too much at the top",
    "hip_hiking": "keep both sides of your hips level during the movement",
    "trunk_rotation": "keep your hips square - don't rotate during the reach",
    "lumbar_lift": "press your lower back firmly into the floor the whole time",
    "limited_hip_flexion": "try to sit further back toward your heels",
    "hips_leaving_floor": "keep your hips and legs relaxed on the floor",
    "knee_not_straightening": "gently straighten your knee a bit more for a better stretch",
    "pelvis_rolling_back": "keep your hips still - only your knee should rotate open",
}

# ---------------------------------------------------------------------------
# Exercise profiles
# ---------------------------------------------------------------------------
BACK_EXERCISE_PROFILES: Dict[str, Dict[str, Any]] = {
    "pelvic_tilt": {
        "mode": "hold",
        "primary_joint": "left_hip",
        "min_angle_change": 15,
        "key_errors": ["insufficient_tilt"],
        "bilateral": False,
        "description": "Pelvic Tilts",
    },
    "cat_cow": {
        "mode": "hold",
        "primary_joint": "left_hip",
        "min_angle_change": 20,
        "key_errors": ["limited_range", "only_lumbar"],
        "bilateral": False,
        "description": "Cat-Cow Stretch",
    },
    "knee_to_chest": {
        "mode": "hold",
        "primary_joint": "left_hip",
        "min_angle_change": 40,
        "key_errors": ["hip_flexion_under_90"],
        "bilateral": False,
        "description": "Knee-to-Chest Stretch",
    },
    "glute_bridge": {
        "mode": "rep",
        "primary_joint": "left_hip",
        "secondary_joint": "right_hip",
        "contracted_angle": 160,
        "extended_angle": 110,
        "ideal_top_angle": 160,
        "key_errors": ["early_descent", "hip_drop", "lumbar_hyperextension"],
        "bilateral": True,
        "description": "Glute Bridges",
    },
    "bird_dog": {
        "mode": "rep",
        "primary_joint": "left_hip",
        "secondary_joint": "right_hip",
        "contracted_angle": 150,
        "extended_angle": 100,
        "ideal_top_angle": 155,
        "key_errors": ["hip_hiking", "trunk_rotation"],
        "bilateral": True,
        "description": "Bird-Dog",
    },
    "dead_bug": {
        "mode": "rep",
        "primary_joint": "left_hip",
        "secondary_joint": "right_hip",
        "contracted_angle": 150,
        "extended_angle": 90,
        "ideal_top_angle": 160,
        "key_errors": ["lumbar_lift"],
        "bilateral": True,
        "description": "Dead Bug",
    },
    "childs_pose": {
        "mode": "prone_fallback",
        "primary_joint": "left_hip",
        "key_errors": ["limited_hip_flexion"],
        "bilateral": False,
        "description": "Child's Pose",
    },
    "mckenzie_press_up": {
        "mode": "prone_fallback",
        "primary_joint": "left_shoulder",
        "key_errors": ["hips_leaving_floor"],
        "bilateral": False,
        "description": "McKenzie Press-Up",
    },
    "hamstring_stretch": {
        "mode": "hold",
        "primary_joint": "left_knee",
        "min_angle_change": 20,
        "key_errors": ["knee_not_straightening"],
        "bilateral": False,
        "description": "Supine Hamstring Stretch",
    },
    "clamshell": {
        "mode": "rep",
        "primary_joint": "left_hip",
        "secondary_joint": "right_hip",
        "contracted_angle": 140,
        "extended_angle": 100,
        "ideal_top_angle": 140,
        "key_errors": ["pelvis_rolling_back"],
        "bilateral": True,
        "description": "Side-Lying Clamshells",
    },
}

BACK_PROFILE_KEYS = set(BACK_EXERCISE_PROFILES.keys())


# ---------------------------------------------------------------------------
# Signal processing helpers
# ---------------------------------------------------------------------------

def _smooth(angles: List[float]) -> List[float]:
    """3-point moving average. Returns same length as input."""
    if len(angles) < 3:
        return angles
    result = []
    for i in range(len(angles)):
        start = max(0, i - 1)
        end = min(len(angles), i + 2)
        result.append(sum(angles[start:end]) / (end - start))
    return result


def _count_reps_back(
    angles: List[float],
    contracted_angle: float,
    extended_angle: float,
    soft_threshold: float = 15.0,
) -> Dict[str, Any]:
    """
    Count reps via state machine for back exercises.
    contracted_angle = peak position (e.g. 160 degrees at top of glute bridge)
    extended_angle   = rest position  (e.g. 110 degrees lying at rest)
    soft_threshold   = how many degrees below contracted_angle still counts as peak entry
    State flow: rest -> peak -> rest = 1 rep
    """
    if len(angles) < 5:
        return {"reps": 0, "per_rep": [], "peak_angles": []}

    smoothed = _smooth(angles)
    reps = []
    peak_angles: List[float] = []
    state = "unknown"
    current_peak: Optional[float] = None
    soft_contracted = contracted_angle - soft_threshold

    for angle in smoothed:
        at_peak = angle >= soft_contracted
        at_rest = angle <= extended_angle

        if state == "unknown":
            if at_rest:
                state = "rest"
            elif at_peak:
                state = "peak"
                current_peak = angle
        elif state == "rest":
            if at_peak:
                state = "peak"
                current_peak = angle
        elif state == "peak":
            if current_peak is not None:
                current_peak = max(current_peak, angle)
            if at_rest:
                reps.append({
                    "rep_number": len(reps) + 1,
                    "peak_angle": round(float(current_peak), 1),
                })
                peak_angles.append(float(current_peak))
                state = "rest"
                current_peak = None

    return {"reps": len(reps), "per_rep": reps, "peak_angles": peak_angles}


def _detect_holds(angles: List[float], min_angle_change: float) -> int:
    """
    Count distinct holds/movement cycles.
    A hold is counted when angle deviates >= min_angle_change from local baseline,
    then returns within 50% of that threshold.
    """
    if len(angles) < 5:
        return 0

    smoothed = _smooth(angles)
    baseline = smoothed[0]
    holds = 0
    in_movement = False

    for angle in smoothed:
        deviation = abs(angle - baseline)
        if not in_movement and deviation >= min_angle_change:
            in_movement = True
        elif in_movement and deviation < min_angle_change * 0.5:
            holds += 1
            in_movement = False
            # Do not update baseline — keep the original rest reference
            # so subsequent holds are detected relative to the same baseline

    if in_movement:
        holds += 1

    return holds


# ---------------------------------------------------------------------------
# Analysis modes
# ---------------------------------------------------------------------------

def _analyze_rep_exercise(
    pose_data: Dict[str, Any],
    profile: Dict[str, Any],
    target_reps: int,
) -> Dict[str, Any]:
    """Rep-based analysis: glute_bridge, bird_dog, dead_bug, clamshell."""
    primary_key = profile["primary_joint"]
    secondary_key = profile.get("secondary_joint")

    primary_angles: List[float] = pose_data["angles"].get(primary_key, [])
    secondary_angles: List[float] = pose_data["angles"].get(secondary_key, []) if secondary_key else []

    primary_result = _count_reps_back(
        primary_angles,
        profile["contracted_angle"],
        profile["extended_angle"],
    )
    secondary_result = _count_reps_back(
        secondary_angles,
        profile["contracted_angle"],
        profile["extended_angle"],
    ) if secondary_angles else {"reps": 0, "per_rep": [], "peak_angles": []}

    reps = primary_result["reps"]
    ideal_top = profile.get("ideal_top_angle", profile["contracted_angle"])
    error_keys = profile.get("key_errors", [])
    errors: List[str] = []

    # Error: insufficient peak angle (early_descent)
    if "early_descent" in error_keys and reps > 0:
        bad = [r for r in primary_result["per_rep"] if r["peak_angle"] < ideal_top - 10]
        if len(bad) > reps * 0.4:
            errors.append("early_descent")

    # Error: insufficient peak hold (lumbar_lift)
    if "lumbar_lift" in error_keys and reps > 0:
        bad = [r for r in primary_result["per_rep"] if r["peak_angle"] < ideal_top - 10]
        if len(bad) > reps * 0.4:
            errors.append("lumbar_lift")

    # Error: asymmetry -> hip_drop / hip_hiking / pelvis_rolling_back
    symmetry_score: Optional[float] = None
    if profile.get("bilateral") and primary_result["reps"] > 0 and secondary_result["reps"] > 0:
        max_r = max(primary_result["reps"], secondary_result["reps"])
        min_r = min(primary_result["reps"], secondary_result["reps"])
        symmetry_score = round(min_r / max_r, 2)
        if symmetry_score < 0.7:
            for err in ("hip_drop", "hip_hiking", "pelvis_rolling_back", "trunk_rotation"):
                if err in error_keys:
                    errors.append(err)
                    break

    peak_list = primary_result.get("peak_angles", [])
    avg_peak = round(statistics.mean(peak_list), 1) if peak_list else 0.0

    return {
        "reps_detected": reps,
        "form_errors": errors,
        "symmetry_score": symmetry_score,
        "key_angle_data": {
            f"{primary_key}_avg_peak": avg_peak,
        },
        "per_rep_data": primary_result["per_rep"],
    }


def _analyze_hold_exercise(
    pose_data: Dict[str, Any],
    profile: Dict[str, Any],
    target_reps: int,
) -> Dict[str, Any]:
    """Hold-based analysis: pelvic_tilt, cat_cow, knee_to_chest, hamstring_stretch."""
    primary_key = profile["primary_joint"]
    angles: List[float] = pose_data["angles"].get(primary_key, [])

    holds = _detect_holds(angles, profile.get("min_angle_change", 15))

    errors: List[str] = []
    if holds == 0 and len(angles) > 5:
        first_error = profile["key_errors"][0] if profile.get("key_errors") else "insufficient_movement"
        errors.append(first_error)

    smoothed_for_rom = _smooth(angles) if angles else []
    rom = round(max(smoothed_for_rom) - min(smoothed_for_rom), 1) if smoothed_for_rom else 0.0

    return {
        "holds_detected": holds,
        "form_errors": errors,
        "symmetry_score": None,
        "key_angle_data": {
            f"{primary_key}_range_of_motion_deg": rom,
            "holds_detected": holds,
        },
    }


def _analyze_prone_fallback(
    pose_data: Dict[str, Any],
    profile: Dict[str, Any],
    target_reps: int,
) -> Dict[str, Any]:
    """
    Prone exercises (childs_pose, mckenzie_press_up).
    MediaPipe struggles with face-down positions - use heuristics,
    flag for single-frame GPT vision only when person is completely undetected.
    """
    person_detected = pose_data.get("person_detected", False)
    frames = pose_data.get("total_frames_processed", 0)
    primary_key = profile["primary_joint"]
    angles: List[float] = pose_data["angles"].get(primary_key, [])

    rom = 0.0
    if len(angles) >= 3:
        rom = max(angles) - min(angles)

    has_movement = rom > 10

    if person_detected and frames > 10 and has_movement:
        confidence = "medium"
        detected = max(1, min(target_reps, int(frames / 10)))
        errors: List[str] = []
    elif person_detected and frames > 5:
        confidence = "low"
        detected = 1
        errors = []
    else:
        confidence = "low"
        detected = 0
        errors = list(profile.get("key_errors", []))

    return {
        "reps_or_holds_detected": detected,
        "form_errors": errors,
        "symmetry_score": None,
        "key_angle_data": {
            f"{primary_key}_range_of_motion_deg": round(rom, 1),
            "frames_with_detection": frames,
        },
        "confidence": confidence,
        "needs_vision_fallback": not person_detected and frames > 5,
    }


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def _compute_scores(
    reps_or_holds_detected: int,
    target_reps_or_holds: int,
    form_errors: List[str],
    num_error_types: int = 5,
) -> Dict[str, int]:
    """Return form_score, completion_score, overall_score (all 0-100)."""
    completion_score = int(
        min(100, (reps_or_holds_detected / max(target_reps_or_holds, 1)) * 100)
    )
    points_per_error = 100 // max(num_error_types, 1)
    form_score = max(0, 100 - len(form_errors) * points_per_error)
    overall_score = int(0.6 * completion_score + 0.4 * form_score)
    return {
        "form_score": form_score,
        "completion_score": completion_score,
        "overall_score": overall_score,
    }


# ---------------------------------------------------------------------------
# GPT calls
# ---------------------------------------------------------------------------

_REPORT_SYSTEM = (
    "You are a physiotherapist reviewing a back exercise video analysis.\n\n"
    "Given the exercise details and quantitative pose analysis results, write TWO sections.\n\n"
    "Respond ONLY with this JSON:\n"
    '{"patient_feedback": "...", "doctor_report": "..."}'
)


async def _generate_back_report(
    analysis_data: Dict[str, Any],
    patient_cue: str = "",
    doctor_notes: str = "",
) -> Dict[str, str]:
    """Use GPT-4o-mini to turn raw back-exercise analysis into dual feedback.
    Returns {"patient_feedback": str, "doctor_report": str}.
    Sends TEXT ONLY — no images. ~250 tokens."""
    client = _get_client()

    exercise_name = analysis_data.get("exercise_type", "unknown")
    user_content = (
        f"Exercise: {exercise_name}\n"
        f"Clinical context: {doctor_notes}\n"
        f"Patient cue used: {patient_cue}\n\n"
        f"Quantitative results from pose analysis:\n"
        f"{json.dumps(analysis_data, indent=2)}\n\n"
        "Write TWO sections:\n"
        "1. PATIENT_FEEDBACK: 2-3 encouraging sentences in plain English. Be specific about what they did well. "
        "If there are form errors, mention ONE correction gently.\n"
        "2. DOCTOR_REPORT: 3-4 clinical sentences. Reference the key angles and form errors. "
        "Flag anything the doctor should follow up on.\n\n"
        'Return ONLY this JSON:\n{"patient_feedback": "...", "doctor_report": "..."}'
    )

    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": _REPORT_SYSTEM},
                {"role": "user", "content": user_content},
            ],
            temperature=0.2,
            max_tokens=350,
        )

        if response.usage:
            log_api_call(
                model="gpt-4o-mini",
                input_tokens=response.usage.prompt_tokens,
                output_tokens=response.usage.completion_tokens,
            )

        result_text = response.choices[0].message.content.strip()
        # Strip markdown fences if present
        if result_text.startswith("```"):
            result_text = result_text.split("```")[1]
            if result_text.startswith("json"):
                result_text = result_text[4:]
            result_text = result_text.strip()

        parsed = json.loads(result_text)
        return {
            "patient_feedback": parsed.get("patient_feedback", ""),
            "doctor_report": parsed.get("doctor_report", ""),
        }

    except Exception as e:
        logger.error(f"[BACK_EXERCISE] Report generation failed: {e}")
        reps = analysis_data.get("reps_or_holds_detected", 0)
        target = analysis_data.get("target_reps", 0)
        fallback = (
            f"Back exercise: {exercise_name}. "
            f"Completed {reps}/{target} reps/holds. "
            f"Analysis completed with local heuristics."
        )
        return {"patient_feedback": fallback, "doctor_report": fallback}


_VISION_PROMPT = """Analyze this single video frame of a patient performing a back rehabilitation exercise.

## YOUR TASK
The patient was asked to perform a prone (face-down) exercise. MediaPipe could not reliably detect the pose because the patient is face-down. 

Determine if the patient appears to be performing the exercise (even partially).

## RESPOND WITH ONLY THIS JSON:
{
  "exercise_detected": true or false,
  "confidence": "high" or "medium" or "low",
  "estimated_reps_or_holds": <number, 0 if not detected>,
  "form_notes": "brief description of what you observe about their position"
}"""


async def _vision_fallback(
    video_path: str,
    profile: Dict[str, Any],
    target_reps: int,
) -> Dict[str, Any]:
    """Single-frame GPT-4o-mini vision for prone exercises when MediaPipe fails.
    Extracts 1 frame and asks GPT if the exercise is being performed."""
    client = _get_client()

    frames_b64 = extract_n_frames(video_path, n=1)
    if not frames_b64:
        return {
            "exercise_detected": False,
            "confidence": "low",
            "estimated_reps_or_holds": 0,
            "form_notes": "Could not extract frame from video.",
        }

    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                f"{_VISION_PROMPT}\n\n"
                                f"Exercise: {profile['description']}\n"
                                f"Expected: {target_reps} reps or holds"
                            ),
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{frames_b64[0]}",
                                "detail": "low",
                            },
                        },
                    ],
                },
            ],
            temperature=0.1,
            max_tokens=200,
        )

        if response.usage:
            log_api_call(
                model="gpt-4o-mini",
                input_tokens=response.usage.prompt_tokens,
                output_tokens=response.usage.completion_tokens,
            )

        result_text = response.choices[0].message.content.strip()
        if result_text.startswith("```"):
            result_text = result_text.split("```")[1]
            if result_text.startswith("json"):
                result_text = result_text[4:]
            result_text = result_text.strip()

        return json.loads(result_text)

    except json.JSONDecodeError as e:
        logger.error(f"[BACK_EXERCISE] Vision JSON parse error: {e}")
        return {
            "exercise_detected": False,
            "confidence": "low",
            "estimated_reps_or_holds": 0,
            "form_notes": "Vision analysis parse error.",
        }
    except Exception as e:
        logger.error(f"[BACK_EXERCISE] Vision fallback failed: {e}")
        return {
            "exercise_detected": False,
            "confidence": "low",
            "estimated_reps_or_holds": 0,
            "form_notes": f"Vision analysis failed: {str(e)}",
        }


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

async def analyze_back_exercise(
    video_path: str,
    exercise_type: str,
    target_reps: int = 10,
    patient_cue: str = "",
    doctor_notes: str = "",
) -> Dict[str, Any]:
    """
    Full back-exercise analysis pipeline:
      1. MediaPipe pose extraction (free, local)
      2. Profile-specific analysis (rep / hold / prone_fallback)
      3. Score computation
      4. GPT-4o-mini text report (1 call, cheap)
      5. Optional GPT vision fallback for prone exercises (1 extra call, only when needed)

    Returns a dict compatible with the compliance record schema.
    """
    if exercise_type not in BACK_EXERCISE_PROFILES:
        supported = list(BACK_PROFILE_KEYS)
        return {
            "compliant": False,
            "status": "not_completed",
            "exercise_type": exercise_type,
            "exercise_detected": "unknown",
            "reps_or_holds_detected": 0,
            "target_reps": target_reps,
            "completion_percentage": 0,
            "form_quality": "unknown",
            "confidence": "low",
            "notes": f"Exercise type '{exercise_type}' not in back exercise profiles. "
                     f"Supported: {', '.join(supported)}",
            "notes_for_doctor": f"Cannot analyze '{exercise_type}'. Supported: {', '.join(supported)}",
            "report": f"Cannot analyze '{exercise_type}'. Supported: {', '.join(supported)}",
            "api_calls": 0,
        }

    profile = BACK_EXERCISE_PROFILES[exercise_type]

    # STEP 1: Pose extraction — local, zero cost
    logger.info(f"[BACK_EXERCISE] Extracting pose from {video_path}")
    pose_data = extract_pose_data(video_path)

    if not pose_data["person_detected"] and profile["mode"] != "prone_fallback":
        return {
            "compliant": False,
            "status": "not_completed",
            "exercise_type": exercise_type,
            "exercise_detected": "none",
            "reps_or_holds_detected": 0,
            "target_reps": target_reps,
            "completion_percentage": 0,
            "form_quality": "unknown",
            "confidence": "low",
            "notes": "No person detected in video. Ensure full body is visible.",
            "notes_for_doctor": "Could not detect a person in the submitted video.",
            "report": "Could not detect a person in the submitted video.",
            "api_calls": 0,
        }

    # STEP 2: Mode-specific analysis — local, zero cost
    api_calls = 0
    vision_result = None

    if profile["mode"] == "rep":
        raw_result = _analyze_rep_exercise(pose_data, profile, target_reps)
        reps_or_holds = raw_result["reps_detected"]
    elif profile["mode"] == "hold":
        raw_result = _analyze_hold_exercise(pose_data, profile, target_reps)
        reps_or_holds = raw_result["holds_detected"]
    else:
        # prone_fallback
        raw_result = _analyze_prone_fallback(pose_data, profile, target_reps)
        reps_or_holds = raw_result["reps_or_holds_detected"]

        # STEP 2b: Vision fallback for prone exercises when MediaPipe failed
        if raw_result.get("needs_vision_fallback"):
            logger.info(
                f"[BACK_EXERCISE] MediaPipe failed for prone exercise '{exercise_type}', "
                f"falling back to GPT vision"
            )
            vision_result = await _vision_fallback(video_path, profile, target_reps)
            api_calls += 1
            if vision_result.get("exercise_detected"):
                reps_or_holds = max(
                    reps_or_holds,
                    vision_result.get("estimated_reps_or_holds", 0),
                )

    form_errors = raw_result.get("form_errors", [])

    # STEP 3: Scoring — local, zero cost
    scores = _compute_scores(reps_or_holds, target_reps, form_errors)

    # STEP 4: GPT text report — 1 API call, cheap
    analysis_for_report = {
        "exercise_type": exercise_type,
        "exercise_description": profile["description"],
        "mode": profile["mode"],
        "reps_or_holds_detected": reps_or_holds,
        "target_reps": target_reps,
        "form_errors": [FORM_ERROR_MESSAGES.get(e, e) for e in form_errors],
        "form_score": scores["form_score"],
        "completion_score": scores["completion_score"],
        "overall_score": scores["overall_score"],
        "key_angle_data": raw_result.get("key_angle_data", {}),
        "symmetry_score": raw_result.get("symmetry_score"),
    }
    dual_feedback = await _generate_back_report(analysis_for_report, patient_cue, doctor_notes)
    api_calls += 1

    patient_feedback = dual_feedback.get("patient_feedback", "")
    doctor_report = dual_feedback.get("doctor_report", "")

    # Assemble final result
    compliant = scores["overall_score"] >= 60
    if reps_or_holds >= target_reps:
        status = "completed"
    elif reps_or_holds > 0:
        status = "partial"
    else:
        status = "not_completed"

    form_quality = (
        "good" if scores["form_score"] >= 80
        else "fair" if scores["form_score"] >= 50
        else "poor"
    )

    confidence = "high" if pose_data["total_frames_processed"] > 20 else "medium"
    if vision_result and vision_result.get("confidence"):
        confidence = vision_result["confidence"]

    return {
        "compliant": compliant,
        "status": status,
        "exercise_type": exercise_type,
        "exercise_detected": exercise_type,
        "reps_or_holds_detected": reps_or_holds,
        "target_reps": target_reps,
        "completion_percentage": scores["completion_score"],
        "form_quality": form_quality,
        "form_errors": [FORM_ERROR_MESSAGES.get(e, e) for e in form_errors],
        "form_score": scores["form_score"],
        "completion_score": scores["completion_score"],
        "overall_score": scores["overall_score"],
        "symmetry_score": raw_result.get("symmetry_score"),
        "key_angle_data": raw_result.get("key_angle_data", {}),
        "confidence": confidence,
        "patient_feedback": patient_feedback,
        "notes": doctor_report,
        "notes_for_doctor": doctor_report,
        "report": doctor_report,
        "doctor_report": doctor_report,
        "vision_analysis": vision_result,
        "raw_data": raw_result,
        "api_calls": api_calls,
    }
