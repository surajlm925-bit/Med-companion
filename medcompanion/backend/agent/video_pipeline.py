"""
agent/video_pipeline.py — Deterministic video processing pipeline.
No agent loop. GPT called ONLY for vision/exercise analysis (1 API call).
"""
import logging
import json
import random
from datetime import datetime, timezone

from db.database import SessionLocal
from services import crud as db_service
from db import models
from config import get_settings

logger = logging.getLogger(__name__)

# Peppy message templates — no LLM needed for these
MEDICINE_COMPLETED_MESSAGES = [
    "Awesome! 💊✅ Your medicine dose is logged. You're on a roll — keep it up! 🔥",
    "Great job! 💊✅ Medicine taken and recorded. You're doing amazing! 💪",
    "Nice work! 💊✅ Dose logged successfully. Keep up the streak! 🌟",
    "Well done! 💊✅ Your medicine is recorded. Consistency is key and you've got it! 🔥",
    "Perfect! 💊✅ Medicine dose confirmed. You're crushing it! 💪🌟",
]

MEDICINE_UNCLEAR_MESSAGES = [
    "Thanks for checking in! 📹 Your video is recorded and your doctor can review it. You're doing great staying consistent! 🌟",
    "Got your video! 📹 It's been logged for your doctor. Keep up the great habit of checking in! 💪",
    "Video received! 📹 Your doctor will review it. Thanks for staying on track! 🌟",
]

EXERCISE_COMPLETED_MESSAGES = [
    "💪 Nice session! {reps} {exercise} logged with {form} form. Keep pushing! 🔥",
    "Great workout! 💪 {reps} {exercise} recorded — {form} form! You're getting stronger! 🌟",
    "Awesome effort! 💪 {reps} {exercise} done with {form} form. Keep it up! 🔥",
]

EXERCISE_UNCLEAR_MESSAGES = [
    "Thanks for sending your video! 📹 Your exercise session has been logged. Keep at it — consistency is everything! 💪",
    "Got your workout video! 📹 Session recorded for your doctor. Every effort counts! 🌟",
]


def classify_result(analysis_result: dict, is_exercise: bool = True) -> str:
    """Classify the analysis result to determine next action.
    
    Returns one of:
      VALID          — save compliance record, mark reminder done, send success message
      NO_PERSON      — reject, ask to refilm (no db record, reminder stays pending)
      NO_MOVEMENT    — reject, give positioning tips (no db record, reminder stays pending)
      WRONG_EXERCISE — reject, show what was detected (no db record, reminder stays pending)
      SYSTEM_ERROR   — save for manual review (db record with status=failed, reminder stays pending)
    """
    # Check if this is a system/analysis failure
    if analysis_result.get("error"):
        return "SYSTEM_ERROR"

    # Medicine videos don't have person_visible / exercise detection — always valid if no error
    if not is_exercise:
        return "VALID"

    # Check if person was visible
    person_detected = analysis_result.get("person_detected", True)
    # Back-exercise analyzer uses "exercise_detected" == "none" to signal no person
    exercise_detected = analysis_result.get("exercise_detected", "")
    if not person_detected or exercise_detected == "none":
        return "NO_PERSON"

    # Get reps from whichever field is present
    reps = (
        analysis_result.get("reps_completed", 0)
        or analysis_result.get("reps_or_holds_detected", 0)
        or analysis_result.get("estimated_reps", 0)
    )

    # If exercise type was explicitly not recognized
    if exercise_detected in ("unknown", "not_detected"):
        return "NO_MOVEMENT"

    # If 0 reps with status indicating failure/incomplete
    status = analysis_result.get("status", "completed")
    if reps == 0 and status in ("not_completed", "failed"):
        return "NO_MOVEMENT"

    # Catch edge case: 0 reps with low confidence (e.g. face selfie where MediaPipe
    # found facial landmarks but no actual exercise — person_detected=True is misleading)
    confidence = analysis_result.get("confidence", "medium")
    if reps == 0 and confidence == "low":
        return "NO_MOVEMENT"

    # Catch edge case: 0 reps with 0% completion (safety net for any status)
    completion = analysis_result.get("completion_percentage", None)
    if reps == 0 and completion == 0 and status != "completed":
        return "NO_MOVEMENT"

    # Valid result — has reps or completed status
    return "VALID"


async def process_medicine_video(patient_id: str, chat_id: str, video_path: str) -> dict:
    """
    Deterministic medicine video pipeline.
    GPT called ONCE for vision analysis. Everything else is DB + templates.
    Classifies result BEFORE acting — system errors don't mark reminder as done.
    """
    from analysis.frames import extract_n_frames
    from analysis.medicine import analyze_medicine_video
    from telegram import Bot
    from bot.templates import rejection_system_error

    settings = get_settings()
    result_summary = {"success": False, "api_calls": 0}

    # Step 1: Get pending reminder (DB only, no API)
    reminder = None
    schedule = None
    with SessionLocal() as db:
        reminder = db_service.get_pending_reminder_for_patient(db, patient_id)
        if reminder:
            schedule = db.query(models.Schedule).filter(
                models.Schedule.id == reminder.schedule_id
            ).first()

    reminder_id = reminder.id if reminder else "no-reminder"
    task_name = schedule.task_name if schedule else "Medicine"
    doctor_id = "doctor-1"  # Hardcoded for POC

    # Step 2: Extract frames (local, free)
    logger.info(f"[PIPELINE] Extracting frames from {video_path}")
    frames_b64 = extract_n_frames(video_path)

    analysis = {}
    frame_extraction_failed = False
    if not frames_b64:
        logger.error(f"[PIPELINE] Frame extraction failed for {video_path}")
        frame_extraction_failed = True
        analysis = {
            "status": "failed",
            "action_observed": "Frame extraction failed",
            "medicine_form": "unknown",
            "confidence": "low",
            "notes_for_doctor": "Could not extract frames from video. File may be corrupted.",
            "error": "Frame extraction failed",
        }
    else:
        # Step 3: GPT Vision analysis (THE ONLY API CALL)
        logger.info(f"[PIPELINE] Calling GPT-4o-mini vision with {len(frames_b64)} frames")
        analysis = analyze_medicine_video(frames_b64)
        result_summary["api_calls"] = 1

    logger.info(f"[PIPELINE] Analysis: status={analysis.get('status')}, confidence={analysis.get('confidence')}")

    # Step 4: Classify result BEFORE saving anything
    classification = classify_result(analysis, is_exercise=False)
    logger.info(f"[PIPELINE] Classification: {classification}")

    status = analysis.get("status", "completed")
    confidence = analysis.get("confidence", "unknown")
    notes_for_doctor = analysis.get("notes_for_doctor", "")

    bot = Bot(token=settings.telegram_bot_token)

    if classification == "VALID" and status == "completed":
        # Save compliant record and mark reminder done
        with SessionLocal() as db:
            completed_at = datetime.now(timezone.utc)

            record = db_service.create_compliance_record(db, {
                "reminder_id": reminder_id,
                "schedule_id": reminder.schedule_id if reminder else "",
                "patient_id": patient_id,
                "doctor_id": doctor_id,
                "task_type": "medicine",
                "task_name": task_name,
                "scheduled_time": str(reminder.scheduled_for) if (reminder and hasattr(reminder, 'scheduled_for')) else None,
                "completed_at": completed_at.isoformat(),
                "status": "completed",
                "delay_minutes": None,
                "ai_analysis": analysis,
                "timestamp": completed_at.isoformat(),
                "is_compliant": True,
            })

            record.analysis_details = json.dumps({
                "action_observed": analysis.get("action_observed", ""),
                "confidence": confidence,
                "medicine_form": analysis.get("medicine_form", ""),
                "notes_for_doctor": notes_for_doctor,
                "reps_completed": 0,
                "target_reps": 0,
                "exercise_type": "",
                "form_quality": ""
            })
            db.commit()
            record_id = record.id

            if reminder:
                db_service.update_reminder(db, reminder_id, {"status": "completed"})

        logger.info(f"[PIPELINE] Compliance record saved: {record_id}")

        # Send success message
        message = random.choice(MEDICINE_COMPLETED_MESSAGES)
        await bot.send_message(chat_id=chat_id, text=message)
        logger.info(f"[PIPELINE] Sent success message: {message[:50]}...")

        # Doctor alert
        alert_severity = "low" if confidence == "high" else "medium"
        with SessionLocal() as db:
            patient = db_service.get_patient(db, patient_id)
            patient_name = patient.name if patient else "Unknown"

            db_service.create_alert(db, {
                "doctor_id": doctor_id,
                "patient_id": patient_id,
                "type": "medicine_completed",
                "severity": alert_severity,
                "title": f"Medicine: {task_name} — completed",
                "message": (
                    f"{patient_name} completed {task_name}. "
                    f"Confidence: {confidence}."
                    + (f" Notes: {notes_for_doctor}" if notes_for_doctor else "")
                ),
            })

        result_summary["success"] = True
        result_summary["status"] = "completed"
        result_summary["record_id"] = record_id

    elif classification == "VALID" and status == "not_completed":
        # GPT saw no medicine-taking action — save record, don't mark reminder done
        with SessionLocal() as db:
            completed_at = datetime.now(timezone.utc)

            record = db_service.create_compliance_record(db, {
                "reminder_id": reminder_id,
                "schedule_id": reminder.schedule_id if reminder else "",
                "patient_id": patient_id,
                "doctor_id": doctor_id,
                "task_type": "medicine",
                "task_name": task_name,
                "scheduled_time": str(reminder.scheduled_for) if (reminder and hasattr(reminder, 'scheduled_for')) else None,
                "completed_at": completed_at.isoformat(),
                "status": "not_completed",
                "delay_minutes": None,
                "ai_analysis": analysis,
                "timestamp": completed_at.isoformat(),
                "is_compliant": False,
            })

            record.analysis_details = json.dumps({
                "action_observed": analysis.get("action_observed", ""),
                "confidence": confidence,
                "medicine_form": analysis.get("medicine_form", ""),
                "notes_for_doctor": notes_for_doctor,
                "reps_completed": 0,
                "target_reps": 0,
                "exercise_type": "",
                "form_quality": ""
            })
            db.commit()
            record_id = record.id

        logger.info(f"[PIPELINE] Medicine not completed — saved record {record_id}, reminder stays pending")

        # Send unclear message
        message = random.choice(MEDICINE_UNCLEAR_MESSAGES)
        await bot.send_message(chat_id=chat_id, text=message)

        # Alert doctor — medium severity since patient sent something but no action observed
        with SessionLocal() as db:
            patient = db_service.get_patient(db, patient_id)
            patient_name = patient.name if patient else "Unknown"

            db_service.create_alert(db, {
                "doctor_id": doctor_id,
                "patient_id": patient_id,
                "type": "medicine_unclear",
                "severity": "medium",
                "title": f"Medicine: {task_name} — no action detected",
                "message": (
                    f"{patient_name} sent a video for {task_name} but no medicine-taking action was observed. "
                    f"Confidence: {confidence}."
                    + (f" Notes: {notes_for_doctor}" if notes_for_doctor else "")
                ),
            })

        result_summary["success"] = True
        result_summary["status"] = "not_completed"
        result_summary["record_id"] = record_id

    else:
        # SYSTEM_ERROR — save failed record, don't mark reminder done
        task_name_medicine = task_name
        message = rejection_system_error(task_name_medicine)
        await bot.send_message(chat_id=chat_id, text=message, parse_mode="Markdown")

        with SessionLocal() as db:
            completed_at = datetime.now(timezone.utc)

            record = db_service.create_compliance_record(db, {
                "reminder_id": reminder_id,
                "schedule_id": reminder.schedule_id if reminder else "",
                "patient_id": patient_id,
                "doctor_id": doctor_id,
                "task_type": "medicine",
                "task_name": task_name,
                "scheduled_time": str(reminder.scheduled_for) if (reminder and hasattr(reminder, 'scheduled_for')) else None,
                "completed_at": completed_at.isoformat(),
                "status": "failed",
                "delay_minutes": None,
                "ai_analysis": analysis,
                "timestamp": completed_at.isoformat(),
                "is_compliant": False,
            })
            db.commit()
            record_id = record.id

        logger.info(f"[PIPELINE] System error — saved failed record {record_id}, reminder stays pending")

        # Alert doctor
        with SessionLocal() as db:
            patient = db_service.get_patient(db, patient_id)
            patient_name = patient.name if patient else "Unknown"

            db_service.create_alert(db, {
                "doctor_id": doctor_id,
                "patient_id": patient_id,
                "type": "medicine_analysis_failed",
                "severity": "high",
                "title": f"Medicine: {task_name} — analysis failed",
                "message": (
                    f"{patient_name}'s medicine video for {task_name} could not be analyzed. "
                    f"{'Frame extraction failed — video may be corrupted.' if frame_extraction_failed else f'Error: {notes_for_doctor}'} "
                    f"Needs manual review."
                ),
            })

        result_summary["success"] = True
        result_summary["status"] = "system_error"
        result_summary["record_id"] = record_id

    result_summary["confidence"] = confidence

    logger.info(f"[PIPELINE] Medicine pipeline complete. API calls: {result_summary['api_calls']}, classification={classification}")
    return result_summary


EXERCISE_BACK_COMPLETED_MESSAGES = [
    "💪 Great back exercise session! {reps_or_holds}/{target} done — form score {form_score}/100. Your doctor has the details! 🌟",
    "Nice work! 🏋️ {reps_or_holds}/{target} completed with form score {form_score}/100. Keep strengthening that back! 💪",
    "Awesome! 🏋️ {reps_or_holds}/{target} reps/holds logged, form {form_score}/100. Consistency pays off! 🔥",
]


async def process_exercise_video(
    patient_id: str, chat_id: str, video_path: str,
    exercise_name: str = "exercise", target_reps: int = 10
) -> dict:
    """
    Deterministic exercise video pipeline.
    MediaPipe is free. GPT called ONCE for text report.
    Classifies result BEFORE saving — only VALID results get a compliance record.
    """
    from analysis.exercise import analyze_exercise_video
    from telegram import Bot
    from bot.templates import rejection_no_person, rejection_no_movement, rejection_system_error

    settings = get_settings()
    result_summary = {"success": False, "api_calls": 0}

    # Step 1: Get pending reminder (DB only)
    reminder = None
    schedule = None
    with SessionLocal() as db:
        reminder = db_service.get_pending_reminder_for_patient(db, patient_id)
        if reminder:
            schedule = db.query(models.Schedule).filter(
                models.Schedule.id == reminder.schedule_id
            ).first()
            if schedule:
                target_reps = schedule.target_reps or target_reps
                # Use schedule task_name if exercise_name is still default
                if exercise_name == "exercise" and schedule.task_name:
                    exercise_name = schedule.task_name

    reminder_id = reminder.id if reminder else "no-reminder"
    task_name = schedule.task_name if schedule else exercise_name
    doctor_id = "doctor-1"

    # Step 2: Analyze (MediaPipe free + 1 GPT text call) — wrapped in try/except
    logger.info(f"[PIPELINE] Analyzing exercise video: {exercise_name}, target={target_reps}")
    analysis = {}
    try:
        analysis = await analyze_exercise_video(video_path, exercise_name, target_reps)
        result_summary["api_calls"] = 1
    except Exception as e:
        logger.error(f"[PIPELINE] Exercise analysis failed: {e}", exc_info=True)
        analysis = {
            "status": "failed",
            "reps_completed": 0,
            "form_quality": "unknown",
            "compliant": False,
            "notes_for_doctor": f"Analysis failed: {e}",
            "confidence": "low",
            "error": str(e),
        }

    status = analysis.get("status", "completed")
    reps = analysis.get("reps_completed", 0)
    form = analysis.get("form_quality", "unknown")

    logger.info(f"[PIPELINE] Exercise analysis: status={status}, reps={reps}, form={form}")

    # Step 3: Classify result BEFORE saving anything
    classification = classify_result(analysis, is_exercise=True)
    logger.info(f"[PIPELINE] Classification: {classification}")

    bot = Bot(token=settings.telegram_bot_token)

    if classification == "VALID":
        # Save compliance record
        with SessionLocal() as db:
            completed_at = datetime.now(timezone.utc)

            record = db_service.create_compliance_record(db, {
                "reminder_id": reminder_id,
                "schedule_id": reminder.schedule_id if reminder else "",
                "patient_id": patient_id,
                "doctor_id": doctor_id,
                "task_type": "exercise",
                "task_name": task_name,
                "scheduled_time": str(reminder.scheduled_for) if (reminder and hasattr(reminder, 'scheduled_for')) else None,
                "completed_at": completed_at.isoformat(),
                "status": status,
                "delay_minutes": None,
                "ai_analysis": analysis,
                "timestamp": completed_at.isoformat(),
                "is_compliant": status in ("completed", "completed_late", "partial"),
            })

            record.analysis_details = json.dumps({
                "action_observed": analysis.get("action_observed", ""),
                "confidence": analysis.get("confidence", ""),
                "medicine_form": "",
                "notes_for_doctor": analysis.get("notes_for_doctor", ""),
                "reps_completed": reps,
                "target_reps": target_reps,
                "exercise_type": exercise_name,
                "form_quality": form
            })
            db.commit()
            record_id = record.id

            if reminder:
                db_service.update_reminder(db, reminder_id, {"status": "completed"})

        logger.info(f"[PIPELINE] Compliance record saved: {record_id}")

        # Send success message
        template = random.choice(EXERCISE_COMPLETED_MESSAGES)
        message = template.format(
            reps=reps,
            exercise=exercise_name.replace("_", " "),
            form=form
        )
        await bot.send_message(chat_id=chat_id, text=message)
        logger.info(f"[PIPELINE] Sent success message: {message[:50]}...")

        # Doctor alert
        notes_for_doctor = analysis.get("notes_for_doctor", "")
        alert_severity = "low" if reps >= target_reps else "medium"
        with SessionLocal() as db:
            patient = db_service.get_patient(db, patient_id)
            patient_name = patient.name if patient else "Unknown"

            db_service.create_alert(db, {
                "doctor_id": doctor_id,
                "patient_id": patient_id,
                "type": "exercise_completed",
                "severity": alert_severity,
                "title": f"Exercise: {task_name} — {reps}/{target_reps} reps, form: {form}",
                "message": (
                    f"{patient_name} completed {task_name}. "
                    f"Reps: {reps}/{target_reps}, form quality: {form}."
                    + (f" Notes: {notes_for_doctor}" if notes_for_doctor else "")
                ),
            })

        result_summary["success"] = True
        result_summary["status"] = status
        result_summary["record_id"] = record_id

    elif classification == "NO_PERSON":
        # Reject — ask to refilm, no compliance record, reminder stays pending
        message = rejection_no_person(task_name)
        await bot.send_message(chat_id=chat_id, text=message, parse_mode="Markdown")
        logger.info(f"[PIPELINE] Rejected: NO_PERSON — no record saved, reminder stays pending")

        # Alert doctor
        with SessionLocal() as db:
            patient = db_service.get_patient(db, patient_id)
            patient_name = patient.name if patient else "Unknown"
            db_service.create_alert(db, {
                "doctor_id": doctor_id,
                "patient_id": patient_id,
                "type": "exercise_no_person",
                "severity": "medium",
                "title": f"Exercise: {task_name} — no person detected",
                "message": f"{patient_name} submitted a video for {task_name} but no person was detected. Patient asked to refilm.",
            })

        result_summary["success"] = True
        result_summary["status"] = "rejected_no_person"

    elif classification == "NO_MOVEMENT":
        # Reject — no movement detected, no compliance record, reminder stays pending
        message = rejection_no_movement(task_name)
        await bot.send_message(chat_id=chat_id, text=message, parse_mode="Markdown")
        logger.info(f"[PIPELINE] Rejected: NO_MOVEMENT — no record saved, reminder stays pending")

        # Alert doctor
        with SessionLocal() as db:
            patient = db_service.get_patient(db, patient_id)
            patient_name = patient.name if patient else "Unknown"
            db_service.create_alert(db, {
                "doctor_id": doctor_id,
                "patient_id": patient_id,
                "type": "exercise_no_movement",
                "severity": "medium",
                "title": f"Exercise: {task_name} — no movement detected",
                "message": f"{patient_name} submitted a video for {task_name} but no exercise movement was detected. Patient given positioning tips.",
            })

        result_summary["success"] = True
        result_summary["status"] = "rejected_no_movement"

    elif classification == "SYSTEM_ERROR":
        # Save failed record for manual review, reminder stays pending
        message = rejection_system_error(task_name)
        await bot.send_message(chat_id=chat_id, text=message, parse_mode="Markdown")

        with SessionLocal() as db:
            completed_at = datetime.now(timezone.utc)
            record = db_service.create_compliance_record(db, {
                "reminder_id": reminder_id,
                "schedule_id": reminder.schedule_id if reminder else "",
                "patient_id": patient_id,
                "doctor_id": doctor_id,
                "task_type": "exercise",
                "task_name": task_name,
                "scheduled_time": str(reminder.scheduled_for) if (reminder and hasattr(reminder, 'scheduled_for')) else None,
                "completed_at": completed_at.isoformat(),
                "status": "failed",
                "delay_minutes": None,
                "ai_analysis": analysis,
                "timestamp": completed_at.isoformat(),
                "is_compliant": False,
            })
            db.commit()
            record_id = record.id

        logger.info(f"[PIPELINE] System error — saved failed record {record_id}, reminder stays pending")

        # Alert doctor
        with SessionLocal() as db:
            patient = db_service.get_patient(db, patient_id)
            patient_name = patient.name if patient else "Unknown"
            db_service.create_alert(db, {
                "doctor_id": doctor_id,
                "patient_id": patient_id,
                "type": "exercise_analysis_failed",
                "severity": "high",
                "title": f"Exercise: {task_name} — analysis failed",
                "message": f"{patient_name}'s {task_name} video analysis failed. Error: {analysis.get('notes_for_doctor', 'Unknown error')}. Needs manual review.",
            })

        result_summary["success"] = True
        result_summary["status"] = "system_error"
        result_summary["record_id"] = record_id

    else:
        # Fallback for unexpected classification — treat as system error
        logger.error(f"[PIPELINE] Unexpected classification: {classification}")
        message = rejection_system_error(task_name)
        await bot.send_message(chat_id=chat_id, text=message, parse_mode="Markdown")
        result_summary["status"] = "unexpected"

    logger.info(f"[PIPELINE] Exercise pipeline complete. API calls: {result_summary['api_calls']}, classification={classification}")
    return result_summary


async def process_back_exercise_video(
    patient_id: str, chat_id: str, video_path: str,
    exercise_type: str, target_reps: int = 10,
) -> dict:
    """
    Back-exercise video pipeline with dual Telegram feedback.
    Classifies result BEFORE saving — only VALID results get a compliance record.
    """
    from analysis.back_exercise_analyzer import analyze_back_exercise
    from bot.templates import back_exercise_patient_feedback, back_exercise_doctor_alert
    from bot.templates import rejection_no_person, rejection_no_movement, rejection_system_error
    from telegram import Bot

    settings = get_settings()
    result_summary = {"success": False, "api_calls": 0}

    # Step 1: Get pending reminder + schedule info (DB only)
    reminder = None
    schedule = None
    patient_cue = ""
    doctor_notes = ""
    with SessionLocal() as db:
        reminder = db_service.get_pending_reminder_for_patient(db, patient_id)
        if reminder:
            schedule = db.query(models.Schedule).filter(
                models.Schedule.id == reminder.schedule_id
            ).first()
            if schedule and schedule.task_template_id:
                template = db.query(models.TaskTemplate).filter(
                    models.TaskTemplate.id == schedule.task_template_id
                ).first()
                if template:
                    patient_cue = template.patient_cue or ""
                    doctor_notes = template.doctor_notes or ""

    reminder_id = reminder.id if reminder else "no-reminder"
    task_name = schedule.task_name if schedule else exercise_type.replace("_", " ").title()
    doctor_id = "doctor-1"  # Hardcoded for POC

    # Step 2: Analyze via BackExerciseAnalyzer (MediaPipe + 1-2 GPT calls)
    logger.info(f"[PIPELINE] Analyzing back exercise: {exercise_type}, target={target_reps}")
    try:
        analysis = await analyze_back_exercise(
            video_path, exercise_type, target_reps,
            patient_cue=patient_cue, doctor_notes=doctor_notes,
        )
    except Exception as e:
        logger.error(f"[PIPELINE] Back exercise analysis failed: {e}", exc_info=True)
        analysis = {
            "status": "failed",
            "reps_or_holds_detected": 0,
            "form_score": 0,
            "overall_score": 0,
            "form_errors": [],
            "compliant": False,
            "confidence": "low",
            "notes_for_doctor": f"Analysis failed: {e}",
            "error": str(e),
        }
    result_summary["api_calls"] = analysis.get("api_calls", 1)

    status = analysis.get("status", "not_completed")
    reps_or_holds = analysis.get("reps_or_holds_detected", 0)
    form_score = analysis.get("form_score", 0)
    overall_score = analysis.get("overall_score", 0)
    form_errors = analysis.get("form_errors", [])
    compliant = analysis.get("compliant", False)

    logger.info(
        f"[PIPELINE] Back exercise analysis: status={status}, "
        f"reps={reps_or_holds}, form={form_score}, overall={overall_score}"
    )

    # Step 3: Classify result BEFORE saving anything
    classification = classify_result(analysis, is_exercise=True)
    logger.info(f"[PIPELINE] Classification: {classification}")

    bot = Bot(token=settings.telegram_bot_token)

    if classification == "VALID":
        # Save compliance record
        with SessionLocal() as db:
            completed_at = datetime.now(timezone.utc)

            record = db_service.create_compliance_record(db, {
                "reminder_id": reminder_id,
                "schedule_id": reminder.schedule_id if reminder else "",
                "patient_id": patient_id,
                "doctor_id": doctor_id,
                "task_type": "exercise",
                "task_name": task_name,
                "scheduled_time": str(reminder.scheduled_for) if (reminder and hasattr(reminder, 'scheduled_for')) else None,
                "completed_at": completed_at.isoformat(),
                "status": status,
                "delay_minutes": None,
                "ai_analysis": analysis,
                "timestamp": completed_at.isoformat(),
                "is_compliant": compliant,
            })

            record.analysis_details = json.dumps({
                "action_observed": f"Back exercise: {exercise_type}",
                "confidence": analysis.get("confidence", ""),
                "medicine_form": "",
                "notes_for_doctor": analysis.get("doctor_report", analysis.get("notes_for_doctor", "")),
                "reps_completed": reps_or_holds,
                "target_reps": target_reps,
                "exercise_type": exercise_type,
                "form_quality": analysis.get("form_quality", ""),
                "form_score": analysis.get("form_score", 0),
                "completion_score": analysis.get("completion_score", 0),
                "overall_score": overall_score,
                "form_errors_detected": analysis.get("form_errors", []),
                "key_angle_data": analysis.get("key_angle_data", {}),
            })
            db.commit()
            record_id = record.id

            if reminder:
                db_service.update_reminder(db, reminder_id, {"status": "completed"})

        logger.info(f"[PIPELINE] Compliance record saved: {record_id}")

        # Patient feedback
        patient_msg = back_exercise_patient_feedback(
            task_name=task_name,
            reps_or_holds=reps_or_holds,
            target=target_reps,
            form_score=form_score,
            overall_score=overall_score,
            patient_feedback=analysis.get("patient_feedback", ""),
            error_tips=form_errors if form_errors else None,
        )
        await bot.send_message(chat_id=chat_id, text=patient_msg, parse_mode="Markdown")
        logger.info(f"[PIPELINE] Sent patient feedback: {patient_msg[:60]}...")

        # Doctor alert
        with SessionLocal() as db:
            patient = db_service.get_patient(db, patient_id)
            patient_name = patient.name if patient else "Unknown"

        doctor_msg = analysis.get("doctor_report", back_exercise_doctor_alert(
            patient_name=patient_name,
            task_name=task_name,
            reps_or_holds=reps_or_holds,
            target=target_reps,
            form_score=form_score,
            overall_score=overall_score,
            form_errors=form_errors if form_errors else None,
        ))
        alert_severity = "low" if overall_score >= 80 else "medium" if overall_score >= 50 else "high"
        with SessionLocal() as db:
            db_service.create_alert(db, {
                "doctor_id": doctor_id,
                "patient_id": patient_id,
                "type": "back_exercise_completed",
                "severity": alert_severity,
                "title": f"Back exercise: {task_name} — {overall_score}/100",
                "message": doctor_msg.replace("*", ""),
            })

        result_summary["success"] = True
        result_summary["status"] = status
        result_summary["record_id"] = record_id
        result_summary["overall_score"] = overall_score
        result_summary["form_score"] = form_score

    elif classification == "NO_PERSON":
        message = rejection_no_person(task_name)
        await bot.send_message(chat_id=chat_id, text=message, parse_mode="Markdown")
        logger.info(f"[PIPELINE] Rejected: NO_PERSON — no record saved, reminder stays pending")

        with SessionLocal() as db:
            patient = db_service.get_patient(db, patient_id)
            patient_name = patient.name if patient else "Unknown"
            db_service.create_alert(db, {
                "doctor_id": doctor_id,
                "patient_id": patient_id,
                "type": "exercise_no_person",
                "severity": "medium",
                "title": f"Back exercise: {task_name} — no person detected",
                "message": f"{patient_name} submitted a video for {task_name} but no person was detected. Patient asked to refilm.",
            })

        result_summary["success"] = True
        result_summary["status"] = "rejected_no_person"

    elif classification == "NO_MOVEMENT":
        message = rejection_no_movement(task_name)
        await bot.send_message(chat_id=chat_id, text=message, parse_mode="Markdown")
        logger.info(f"[PIPELINE] Rejected: NO_MOVEMENT — no record saved, reminder stays pending")

        with SessionLocal() as db:
            patient = db_service.get_patient(db, patient_id)
            patient_name = patient.name if patient else "Unknown"
            db_service.create_alert(db, {
                "doctor_id": doctor_id,
                "patient_id": patient_id,
                "type": "exercise_no_movement",
                "severity": "medium",
                "title": f"Back exercise: {task_name} — no movement detected",
                "message": f"{patient_name} submitted a video for {task_name} but no exercise movement was detected. Patient given positioning tips.",
            })

        result_summary["success"] = True
        result_summary["status"] = "rejected_no_movement"

    elif classification == "SYSTEM_ERROR":
        message = rejection_system_error(task_name)
        await bot.send_message(chat_id=chat_id, text=message, parse_mode="Markdown")

        with SessionLocal() as db:
            completed_at = datetime.now(timezone.utc)
            record = db_service.create_compliance_record(db, {
                "reminder_id": reminder_id,
                "schedule_id": reminder.schedule_id if reminder else "",
                "patient_id": patient_id,
                "doctor_id": doctor_id,
                "task_type": "exercise",
                "task_name": task_name,
                "scheduled_time": str(reminder.scheduled_for) if (reminder and hasattr(reminder, 'scheduled_for')) else None,
                "completed_at": completed_at.isoformat(),
                "status": "failed",
                "delay_minutes": None,
                "ai_analysis": analysis,
                "timestamp": completed_at.isoformat(),
                "is_compliant": False,
            })
            db.commit()
            record_id = record.id

        logger.info(f"[PIPELINE] System error — saved failed record {record_id}, reminder stays pending")

        with SessionLocal() as db:
            patient = db_service.get_patient(db, patient_id)
            patient_name = patient.name if patient else "Unknown"
            db_service.create_alert(db, {
                "doctor_id": doctor_id,
                "patient_id": patient_id,
                "type": "exercise_analysis_failed",
                "severity": "high",
                "title": f"Back exercise: {task_name} — analysis failed",
                "message": f"{patient_name}'s {task_name} video analysis failed. Error: {analysis.get('notes_for_doctor', 'Unknown error')}. Needs manual review.",
            })

        result_summary["success"] = True
        result_summary["status"] = "system_error"
        result_summary["record_id"] = record_id

    else:
        logger.error(f"[PIPELINE] Unexpected classification: {classification}")
        message = rejection_system_error(task_name)
        await bot.send_message(chat_id=chat_id, text=message, parse_mode="Markdown")
        result_summary["status"] = "unexpected"

    logger.info(
        f"[PIPELINE] Back exercise pipeline complete. "
        f"API calls: {result_summary['api_calls']}, "
        f"classification: {classification}"
    )
    return result_summary
