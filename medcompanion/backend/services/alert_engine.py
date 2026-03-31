"""
services/alert_engine.py — Evaluates alert rules and creates alerts in Firestore.
"""
import logging

from db.database import SessionLocal
from services import crud

logger = logging.getLogger(__name__)

LOW_COMPLIANCE_THRESHOLD = 50  # % — trigger low_compliance alert below this
CONSECUTIVE_MISSED_THRESHOLD = 3  # trigger missed_task alert after N consecutive misses


async def check_and_create_alerts(patient_id: str, doctor_id: str, task_name: str) -> None:
    """
    Run alert rule checks for a patient after a compliance record is saved.
    Call this after every video analysis / missed-task event.
    """
    db = SessionLocal()
    try:
        records = crud.list_compliance_records(db, patient_id, limit=30)
        records_dict = [{"status": r.status, "task_name": r.task_name} for r in records]

        await _check_low_compliance(db, patient_id, doctor_id, records_dict)
        await _check_consecutive_missed(db, patient_id, doctor_id, task_name, records_dict)
    finally:
        db.close()


async def _check_low_compliance(db, patient_id: str, doctor_id: str, records: list[dict]) -> None:
    if not records:
        return
    from services.compliance_scorer import score_from_records
    score = score_from_records(records)
    if score < LOW_COMPLIANCE_THRESHOLD:
        crud.create_alert(db, {
            "doctor_id": doctor_id,
            "patient_id": patient_id,
            "type": "low_compliance",
            "severity": "high" if score < 30 else "medium",
            "title": f"Low compliance: {score}%",
            "message": (
                f"Patient's overall compliance has dropped to {score}% "
                f"(last {len(records)} tasks)."
            ),
        })
        logger.info(f"Created low_compliance alert for patient {patient_id}")


async def _check_consecutive_missed(
    db, patient_id: str, doctor_id: str, task_name: str, records: list[dict]
) -> None:
    task_records = [r for r in records if r.get("task_name") == task_name]
    # Check last N
    recent = task_records[:CONSECUTIVE_MISSED_THRESHOLD]
    if len(recent) == CONSECUTIVE_MISSED_THRESHOLD and all(
        r.get("status") == "missed" for r in recent
    ):
        crud.create_alert(db, {
            "doctor_id": doctor_id,
            "patient_id": patient_id,
            "type": "missed_task",
            "severity": "medium",
            "title": f"{CONSECUTIVE_MISSED_THRESHOLD} consecutive missed: {task_name}",
            "message": (
                f"Patient has missed '{task_name}' "
                f"{CONSECUTIVE_MISSED_THRESHOLD} times in a row."
            ),
        })
        logger.info(f"Created missed_task alert for patient {patient_id}, task {task_name}")


def create_side_effect_alert(db, patient_id: str, doctor_id: str, description: str) -> None:
    crud.create_alert(db, {
        "doctor_id": doctor_id,
        "patient_id": patient_id,
        "type": "side_effect",
        "severity": "high",
        "title": "Patient reported side effect",
        "message": description,
    })
    logger.info(f"Created side_effect alert for patient {patient_id}")
