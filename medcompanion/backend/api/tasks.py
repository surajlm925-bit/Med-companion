"""
api/tasks.py — Task Library (Template) CRUD endpoints.
Allows doctors to manage reusable exercise and task templates
and upload instruction videos.
"""
import logging
import os
import uuid
import shutil
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from db.database import get_db
from services import crud as db_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/tasks", tags=["tasks"])

DOC_ID = "doctor-1"

# Directory where task instruction videos are stored
VIDEOS_DIR = Path("uploads/task_videos")
VIDEOS_DIR.mkdir(parents=True, exist_ok=True)


class TaskTemplateCreate(BaseModel):
    task_type: str  # 'exercise' | 'general'
    name: str
    description: Optional[str] = None
    default_sets: Optional[int] = None
    default_reps: Optional[int] = None
    default_instructions: Optional[str] = None


class TaskTemplateOut(BaseModel):
    id: str
    task_type: str
    name: str
    description: Optional[str]
    video_filename: Optional[str]
    default_sets: Optional[int]
    default_reps: Optional[int]
    default_instructions: Optional[str]
    instruction_video_url: Optional[str] = None
    patient_cue: Optional[str] = None
    recording_instructions: Optional[str] = None
    doctor_notes: Optional[str] = None
    created_at: Optional[str]

    class Config:
        from_attributes = True


@router.get("/", response_model=list[TaskTemplateOut])
def list_templates(db: Session = Depends(get_db)):
    return db_service.list_task_templates(db, DOC_ID)


@router.post("/", response_model=TaskTemplateOut, status_code=201)
def create_template(body: TaskTemplateCreate, db: Session = Depends(get_db)):
    data = body.model_dump()
    data["doctor_id"] = DOC_ID
    return db_service.create_task_template(db, data)


@router.delete("/{template_id}")
def delete_template(template_id: str, db: Session = Depends(get_db)):
    tpl = db_service.get_task_template(db, template_id)
    if not tpl:
        raise HTTPException(status_code=404, detail="Template not found")
    # Remove associated video if present
    if tpl.video_filename:
        video_path = VIDEOS_DIR / tpl.video_filename
        if video_path.exists():
            os.remove(video_path)
    db_service.delete_task_template(db, template_id)
    return {"deleted": True}


@router.post("/{template_id}/upload-video")
async def upload_video(
    template_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    tpl = db_service.get_task_template(db, template_id)
    if not tpl:
        raise HTTPException(status_code=404, detail="Template not found")

    # Validate file type
    allowed = {"video/mp4", "video/quicktime", "video/webm"}
    if file.content_type not in allowed:
        raise HTTPException(status_code=400, detail="Only MP4, MOV, and WebM videos are allowed.")

    ext = Path(file.filename).suffix or ".mp4"
    filename = f"{template_id}{ext}"
    save_path = VIDEOS_DIR / filename

    with save_path.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    # Update template record
    db_service.get_task_template(db, template_id)
    from db.database import SessionLocal
    with SessionLocal() as s:
        s.query(__import__("db.models", fromlist=["TaskTemplate"]).TaskTemplate).filter_by(
            id=template_id
        ).update({"video_filename": filename})
        s.commit()

    return {"video_filename": filename, "url": f"/task-videos/{filename}"}
