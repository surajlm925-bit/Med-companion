"""
services/compliance_scorer.py — Calculates patient overall compliance score.
"""
import logging
from typing import Optional

from db.database import SessionLocal
from services import crud

logger = logging.getLogger(__name__)


def score_from_records(records: list[dict]) -> float:
    """
    Calculate a 0-100 compliance score from a list of compliance records.
    Weights: completed=1.0, completed_late=0.7, partial=0.5, unclear=0.3, missed/invalid=0.0
    """
    if not records:
        return 0.0

    weights = {
        "completed": 1.0,
        "completed_late": 0.7,
        "partial": 0.5,
        "unclear": 0.3,
        "missed": 0.0,
        "invalid": 0.0,
    }
    total = sum(weights.get(r.get("status", "missed"), 0.0) for r in records)
    score = (total / len(records)) * 100
    return round(score, 1)


async def update_patient_score(patient_id: str) -> float:
    """Recalculate and persist the patient's overall compliance score."""
    db = SessionLocal()
    try:
        records = crud.list_compliance_records(db, patient_id, limit=30)
        # convert models to dict if needed by score_from_records, or score_from_records handles it
        # records returned by crud are SQLAlchemy models, we need dicts, or change score_from_records
        records_dict = [{"status": r.status} for r in records]
        score = score_from_records(records_dict)
        crud.update_patient(db, patient_id, {"overall_compliance_score": score})
        logger.info(f"Updated compliance score for patient {patient_id}: {score}%")
        return score
    finally:
        db.close()
