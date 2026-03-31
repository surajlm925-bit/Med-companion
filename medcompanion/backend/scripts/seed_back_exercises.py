"""
Seed script: inserts 10 back exercise TaskTemplates.
- Adds missing columns to task_templates via ALTER TABLE (idempotent)
- Checks by name before inserting (safe to re-run)

Run: cd backend && python scripts/seed_back_exercises.py
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv
load_dotenv()

from sqlalchemy import text
from db.database import SessionLocal, engine, Base
from db import models

BACK_EXERCISES = [
    {
        "name": "Pelvic Tilts",
        "task_type": "exercise",
        "description": "Lie on back, knees bent. Flatten lower back against floor by tightening abs and tilting pelvis. Hold 5s, release.",
        "instruction_video_url": "https://www.youtube.com/watch?v=bpA7mnxH5Ss",
        "default_reps": 10,
        "default_sets": 3,
        "target_joints": ["hip", "lumbar"],
        "exercise_category": "back",
        "analysis_profile": "pelvic_tilt",
        "patient_cue": "Imagine pressing your belly button to the floor.",
        "recording_instructions": "Side profile, camera at hip level. Wear a form-fitting shirt so your lower back is visible.",
        "doctor_notes": "Good for lumbar stabilization. Check for lumbar flattening vs anterior tilt.",
    },
    {
        "name": "Cat-Cow Stretch",
        "task_type": "exercise",
        "description": "On all fours. Arch back up (cat), then dip belly down (cow). Smooth, rhythmic movement.",
        "instruction_video_url": "https://www.youtube.com/watch?v=kqnua4rHVVA",
        "default_reps": 10,
        "default_sets": 2,
        "target_joints": ["lumbar", "thoracic", "hip"],
        "exercise_category": "back",
        "analysis_profile": "cat_cow",
        "patient_cue": "Move slowly — breathe out as you arch, breathe in as you dip.",
        "recording_instructions": "Side profile, all fours. Camera at waist height, 5-7 feet away.",
        "doctor_notes": "Monitor full spinal segmental motion. Flag if movement is only lumbar or only thoracic.",
    },
    {
        "name": "Knee-to-Chest Stretch",
        "task_type": "exercise",
        "description": "Lie on back. Pull one or both knees to chest, hold 20-30s. Releases lower back tension.",
        "instruction_video_url": "https://www.youtube.com/watch?v=4O9znxMNMeE",
        "default_reps": 5,
        "default_sets": 2,
        "target_joints": ["hip", "lumbar"],
        "exercise_category": "back",
        "analysis_profile": "knee_to_chest",
        "patient_cue": "Hug your knees gently — don't strain your neck.",
        "recording_instructions": "Side profile, lying down. Ensure hips and knees are centered in the frame.",
        "doctor_notes": "Check hip flexion range. Flag if patient can't bring knee past 90° hip flexion.",
    },
    {
        "name": "Glute Bridges",
        "task_type": "exercise",
        "description": "Lie on back, knees bent. Push hips up to form a straight line from shoulders to knees. Squeeze glutes at top.",
        "instruction_video_url": "https://www.youtube.com/watch?v=OUgsJ8-Vi0E",
        "default_reps": 12,
        "default_sets": 3,
        "target_joints": ["hip", "knee", "lumbar"],
        "exercise_category": "back",
        "analysis_profile": "glute_bridge",
        "patient_cue": "Squeeze your glutes hard at the top before lowering slowly.",
        "recording_instructions": "Side profile. Camera at hip height. Ensure full body from shoulders to knees is visible.",
        "doctor_notes": "Look for full hip extension and neutral spine at top. Flag hip drop or lumbar hyperextension.",
    },
    {
        "name": "Bird-Dog",
        "task_type": "exercise",
        "description": "On all fours, extend opposite arm and leg simultaneously. Hold 5s, alternate sides. Keep core braced.",
        "instruction_video_url": "https://www.youtube.com/watch?v=wiFNA3sqjCA",
        "default_reps": 8,
        "default_sets": 3,
        "target_joints": ["shoulder", "hip", "lumbar"],
        "exercise_category": "back",
        "analysis_profile": "bird_dog",
        "patient_cue": "Don't let your hips rotate — imagine balancing a glass of water on your back.",
        "recording_instructions": "Side profile, all fours. Ensure enough space to see fully extended arm and leg.",
        "doctor_notes": "Key errors: hip hiking, trunk rotation, not reaching full extension. Score symmetry left vs right.",
    },
    {
        "name": "Dead Bug",
        "task_type": "exercise",
        "description": "Lie on back, arms up, knees bent at 90 degrees. Lower opposite arm and leg toward floor while keeping lower back flat.",
        "instruction_video_url": "https://www.youtube.com/watch?v=qlrGZsOaVRw",
        "default_reps": 8,
        "default_sets": 3,
        "target_joints": ["shoulder", "hip", "lumbar"],
        "exercise_category": "back",
        "analysis_profile": "dead_bug",
        "patient_cue": "Lower back must stay pressed to the floor the entire time.",
        "recording_instructions": "Side profile, camera at floor/waist level. Ensure the gap (or lack of) between back and floor is visible.",
        "doctor_notes": "Critical: lumbar must not lift during limb lowering. This is the main form error to detect.",
    },
    {
        "name": "Child's Pose",
        "task_type": "exercise",
        "description": "Kneel, sit back on heels, reach arms forward on floor. Hold 30-60s. Gentle spinal decompression stretch.",
        "instruction_video_url": "https://www.youtube.com/watch?v=qKM-w4_-9c0",
        "default_reps": 3,
        "default_sets": 1,
        "target_joints": ["lumbar", "hip", "shoulder"],
        "exercise_category": "back",
        "analysis_profile": "childs_pose",
        "patient_cue": "Let gravity do the work -- breathe deeply and relax further into it.",
        "recording_instructions": "Side profile. Camera at waist height, ensuring head and hips are in frame.",
        "doctor_notes": "Check if patient can sit back fully on heels. Flag limited hip flexion or inability to reach forward.",
    },
    {
        "name": "McKenzie Press-Up",
        "task_type": "exercise",
        "description": "Lie face down. Place hands under shoulders and press upper body up, keeping hips on floor. Hold 10s.",
        "instruction_video_url": "https://www.youtube.com/watch?v=kyEF16tBBxo",
        "default_reps": 10,
        "default_sets": 2,
        "target_joints": ["lumbar", "shoulder"],
        "exercise_category": "back",
        "analysis_profile": "mckenzie_press_up",
        "patient_cue": "Keep your hips and legs relaxed on the floor -- only your upper body lifts.",
        "recording_instructions": "Side profile, camera at floor level. Essential to see if hips stay on the floor.",
        "doctor_notes": "Key for disc herniations. Monitor: hips leaving floor (contraindicated), elbow extension range, pain response.",
    },
    {
        "name": "Supine Hamstring Stretch",
        "task_type": "exercise",
        "description": "Lie on back. Lift one leg, hold behind thigh or calf, straighten knee gently. Hold 30s per side.",
        "instruction_video_url": "https://www.youtube.com/watch?v=KNvJyfrSqW4",
        "default_reps": 3,
        "default_sets": 2,
        "target_joints": ["knee", "hip", "lumbar"],
        "exercise_category": "back",
        "analysis_profile": "hamstring_stretch",
        "patient_cue": "Keep your other leg flat on the floor and don't force the stretch.",
        "recording_instructions": "Side profile, camera at hip level. Ensure full extension of both legs is visible.",
        "doctor_notes": "Measure angle of hip flexion. Flag if knee won't straighten past 30 degrees of flexion -- tight hamstrings affecting lumbar.",
    },
    {
        "name": "Side-Lying Clamshells",
        "task_type": "exercise",
        "description": "Lie on side, hips and knees bent. Rotate top knee open like a clamshell without rolling pelvis. Hold 2s at top.",
        "instruction_video_url": "https://www.youtube.com/watch?v=LKLo0eBRFiA",
        "default_reps": 15,
        "default_sets": 3,
        "target_joints": ["hip", "lumbar"],
        "exercise_category": "back",
        "analysis_profile": "clamshell",
        "patient_cue": "Don't let your hips roll back -- the movement is only in the hip joint.",
        "recording_instructions": "45-degree angle from behind or side. Ensure the camera can see if your pelvis rolls backward.",
        "doctor_notes": "Hip external rotation ROM. Key error: pelvis rolling backward to compensate. Check symmetry both sides.",
    },
]

NEW_COLUMNS = [
    ("instruction_video_url", "VARCHAR"),
    ("exercise_category", "VARCHAR"),
    ("analysis_profile", "VARCHAR"),
    ("patient_cue", "TEXT"),
    ("doctor_notes", "TEXT"),
    ("target_joints", "JSON"),
    ("recording_instructions", "TEXT"),
]


def ensure_columns(db):
    """Add missing columns via ALTER TABLE. Safe to run multiple times."""
    rows = db.execute(text("PRAGMA table_info(task_templates)")).fetchall()
    existing_cols = {row[1] for row in rows}

    for col_name, col_type in NEW_COLUMNS:
        if col_name not in existing_cols:
            db.execute(text(f"ALTER TABLE task_templates ADD COLUMN {col_name} {col_type}"))
            print(f"  [MIGRATED] Added column: {col_name}")
        else:
            print(f"  [EXISTS]   Column already present: {col_name}")
    db.commit()


def seed_exercises(db):
    inserted = 0
    skipped = 0
    try:
        for ex in BACK_EXERCISES:
            existing = db.query(models.TaskTemplate).filter_by(name=ex["name"]).first()
            if existing:
                print(f"  [SKIPPED]  {ex['name']}")
                skipped += 1
                continue

            template = models.TaskTemplate(
                doctor_id="doctor-1",
                task_type=ex["task_type"],
                name=ex["name"],
                description=ex["description"],
                default_sets=ex["default_sets"],
                default_reps=ex["default_reps"],
                instruction_video_url=ex.get("instruction_video_url"),
                exercise_category=ex.get("exercise_category"),
                analysis_profile=ex.get("analysis_profile"),
                patient_cue=ex.get("patient_cue"),
                doctor_notes=ex.get("doctor_notes"),
                target_joints=ex.get("target_joints"),
                recording_instructions=ex.get("recording_instructions"),
            )
            db.add(template)
            print(f"  [INSERTED] {ex['name']}")
            inserted += 1

        db.commit()
        print(f"\nSummary: {inserted} inserted, {skipped} skipped.")
    except Exception as e:
        db.rollback()
        print(f"  [ERROR] Seed failed, rolled back: {e}")
        raise


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        print("Step 1: Ensuring columns exist on task_templates...")
        ensure_columns(db)

        print("\nStep 2: Seeding back exercises...")
        seed_exercises(db)

    print("\nDone! Back exercises are ready.")
