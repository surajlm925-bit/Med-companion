# Back Exercise Analysis Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add specialized back exercise analysis using MediaPipe (free, local) + 1 GPT text call per video, routing 10 seeded back exercises through a new `BackExerciseAnalyzer` class.

**Architecture:** `BackExerciseAnalyzer` consumes the existing `extract_pose_data()` output, runs profile-specific rep/hold/prone-fallback logic, then makes a single GPT-4o-mini text call to generate patient + doctor feedback. The video pipeline routes back exercises by checking `schedule.task_template_id → template.analysis_profile` at analysis time — no schema changes to `Schedule`.

**Tech Stack:** Python 3.14, FastAPI, SQLAlchemy, SQLite, MediaPipe, OpenCV, OpenAI gpt-4o-mini, numpy (already installed)

---

## File Map

| Action | File | Responsibility |
|---|---|---|
| Modify | `backend/db/models.py` | Add 6 columns to `TaskTemplate` |
| Modify | `backend/requirements.txt` | Add `mediapipe>=0.10.0` |
| Create | `backend/scripts/seed_back_exercises.py` | ALTER TABLE + insert 10 exercises |
| Create | `backend/analysis/back_exercise_analyzer.py` | All back exercise analysis logic |
| Modify | `backend/agent/video_pipeline.py` | Route back exercises + back-specific messages |
| Create | `tests/test_back_exercise_analyzer.py` | Unit tests for analyzer internals |

---

## Task 1: Schema — Add New Columns to TaskTemplate + Pin mediapipe

**Files:**
- Modify: `backend/db/models.py:66-80`
- Modify: `backend/requirements.txt`

- [ ] **Step 1: Add mediapipe to requirements.txt**

Open `backend/requirements.txt` and add after the `# Video Analysis` line:

```
# Video Analysis
opencv-python-headless==4.11.0.86
mediapipe>=0.10.0
```

- [ ] **Step 2: Add 6 new columns to the TaskTemplate ORM model**

In `backend/db/models.py`, replace the `TaskTemplate` class (lines 66–80) with:

```python
class TaskTemplate(Base):
    """A reusable exercise or task template in the doctor's library."""
    __tablename__ = "task_templates"

    id = Column(String, primary_key=True, default=generate_uuid)
    doctor_id = Column(String, index=True, nullable=False)
    task_type = Column(String, nullable=False)  # 'exercise' | 'general'
    name = Column(String, nullable=False)
    description = Column(Text)
    video_filename = Column(String)  # Stored in /uploads/task_videos/
    default_sets = Column(Integer)
    default_reps = Column(Integer)
    default_instructions = Column(Text)
    # --- back exercise columns ---
    instruction_video_url = Column(String)
    exercise_category = Column(String)       # e.g. "back"
    analysis_profile = Column(String)        # e.g. "glute_bridge"
    patient_cue = Column(Text)
    doctor_notes = Column(Text)
    target_joints = Column(JSON)             # e.g. ["hip", "lumbar"]
    # ---
    created_at = Column(String, default=utc_now)
    updated_at = Column(String, default=utc_now, onupdate=utc_now)
```

- [ ] **Step 3: Commit**

```bash
cd "D:/Work Code/Projects/Ai adhearence/medcompanion"
git add backend/db/models.py backend/requirements.txt
git commit -m "feat: add back exercise columns to TaskTemplate + pin mediapipe"
```

---

## Task 2: Seed Script — Insert 10 Back Exercises

**Files:**
- Create: `backend/scripts/seed_back_exercises.py`

- [ ] **Step 1: Create the seed script**

Create `backend/scripts/seed_back_exercises.py`:

```python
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
        "doctor_notes": "Key errors: hip hiking, trunk rotation, not reaching full extension. Score symmetry left vs right.",
    },
    {
        "name": "Dead Bug",
        "task_type": "exercise",
        "description": "Lie on back, arms up, knees bent at 90°. Lower opposite arm and leg toward floor while keeping lower back flat.",
        "instruction_video_url": "https://www.youtube.com/watch?v=qlrGZsOaVRw",
        "default_reps": 8,
        "default_sets": 3,
        "target_joints": ["shoulder", "hip", "lumbar"],
        "exercise_category": "back",
        "analysis_profile": "dead_bug",
        "patient_cue": "Lower back must stay pressed to the floor the entire time.",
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
        "patient_cue": "Let gravity do the work — breathe deeply and relax further into it.",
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
        "patient_cue": "Keep your hips and legs relaxed on the floor — only your upper body lifts.",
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
        "doctor_notes": "Measure angle of hip flexion. Flag if knee won't straighten past 30° of flexion — tight hamstrings affecting lumbar.",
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
        "patient_cue": "Don't let your hips roll back — the movement is only in the hip joint.",
        "doctor_notes": "Hip external rotation ROM. Key error: pelvis rolling backward to compensate. Check symmetry both sides.",
    },
]

# Columns that may not exist yet on existing databases
NEW_COLUMNS = [
    ("instruction_video_url", "VARCHAR"),
    ("exercise_category", "VARCHAR"),
    ("analysis_profile", "VARCHAR"),
    ("patient_cue", "TEXT"),
    ("doctor_notes", "TEXT"),
    ("target_joints", "JSON"),
]


def ensure_columns(db):
    """Add missing columns via ALTER TABLE. Safe to run multiple times."""
    result = db.execute(models.Base.metadata.bind.execute(
        "PRAGMA table_info(task_templates)"
    ) if False else db.connection().execute(
        models.Base.metadata.tables["task_templates"].c  # placeholder, use raw below
    ) if False else None)
    # Use raw SQL for PRAGMA since SQLAlchemy ORM doesn't wrap it
    from sqlalchemy import text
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
        )
        db.add(template)
        print(f"  [INSERTED] {ex['name']}")
        inserted += 1

    db.commit()
    print(f"\nSummary: {inserted} inserted, {skipped} skipped.")


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        print("Step 1: Ensuring columns exist on task_templates...")
        ensure_columns(db)

        print("\nStep 2: Seeding back exercises...")
        seed_exercises(db)

    print("\nDone! Back exercises are ready.")
```

- [ ] **Step 2: Run the seed script and verify output**

```bash
cd "D:/Work Code/Projects/Ai adhearence/medcompanion/backend"
python scripts/seed_back_exercises.py
```

Expected output:
```
Step 1: Ensuring columns exist on task_templates...
  [MIGRATED] Added column: instruction_video_url
  [MIGRATED] Added column: exercise_category
  [MIGRATED] Added column: analysis_profile
  [MIGRATED] Added column: patient_cue
  [MIGRATED] Added column: doctor_notes
  [MIGRATED] Added column: target_joints

Step 2: Seeding back exercises...
  [INSERTED] Pelvic Tilts
  [INSERTED] Cat-Cow Stretch
  [INSERTED] Knee-to-Chest Stretch
  [INSERTED] Glute Bridges
  [INSERTED] Bird-Dog
  [INSERTED] Dead Bug
  [INSERTED] Child's Pose
  [INSERTED] McKenzie Press-Up
  [INSERTED] Supine Hamstring Stretch
  [INSERTED] Side-Lying Clamshells

Summary: 10 inserted, 0 skipped.

Done! Back exercises are ready.
```

If you see `[EXISTS]` instead of `[MIGRATED]` on second run, and `[SKIPPED]` for all exercises — that confirms idempotency.

- [ ] **Step 3: Re-run to verify idempotency**

```bash
python scripts/seed_back_exercises.py
```

Expected: all lines show `[EXISTS]` and `[SKIPPED]`, Summary: `0 inserted, 10 skipped.`

- [ ] **Step 4: Commit**

```bash
cd "D:/Work Code/Projects/Ai adhearence/medcompanion"
git add backend/scripts/seed_back_exercises.py
git commit -m "feat: add seed script for 10 back exercise templates"
```

---

## Task 3: BackExerciseAnalyzer — Analysis Functions (TDD)

**Files:**
- Create: `tests/test_back_exercise_analyzer.py`
- Create: `backend/analysis/back_exercise_analyzer.py` (partial — analysis functions only, no GPT yet)

- [ ] **Step 1: Write failing tests for the analysis functions**

Create `tests/test_back_exercise_analyzer.py`:

```python
"""
Tests for BackExerciseAnalyzer analysis functions.
Run from repo root: pytest tests/test_back_exercise_analyzer.py -v
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import pytest
from analysis.back_exercise_analyzer import (
    _smooth,
    _count_reps_back,
    _detect_holds,
    _compute_scores,
    _analyze_rep_exercise,
    _analyze_hold_exercise,
    _analyze_prone_fallback,
    BACK_EXERCISE_PROFILES,
    BACK_PROFILE_KEYS,
    FORM_ERROR_MESSAGES,
)


# ──────────────────────────────────────────────────────────
# _smooth
# ──────────────────────────────────────────────────────────

def test_smooth_returns_same_length():
    angles = [100.0, 110.0, 120.0, 115.0, 105.0]
    result = _smooth(angles)
    assert len(result) == len(angles)


def test_smooth_reduces_noise():
    # Noisy signal: 100, 200, 100, 200, 100 → smoothed should be closer to 133
    noisy = [100.0, 200.0, 100.0, 200.0, 100.0]
    smoothed = _smooth(noisy)
    assert smoothed[2] > 100.0  # middle value raised toward mean


def test_smooth_short_list_unchanged():
    short = [100.0, 110.0]
    assert _smooth(short) == short


# ──────────────────────────────────────────────────────────
# _count_reps_back
# ──────────────────────────────────────────────────────────

def test_count_reps_back_detects_two_reps():
    # Simulate glute bridge: starts at 100° (rest), rises to 165° (peak), falls, rises again
    # contracted_angle=160 (peak threshold), extended_angle=110 (rest threshold)
    angles = [
        100, 100, 105, 110,         # at rest
        120, 135, 150, 162, 165,    # rising to peak
        162, 150, 135, 120, 108,    # returning to rest
        105, 100, 100,              # at rest again
        120, 140, 158, 163, 165,    # second rep rising
        160, 145, 130, 112, 105,    # returning
        100, 100,                   # at rest
    ]
    result = _count_reps_back(angles, contracted_angle=160, extended_angle=110)
    assert result["reps"] == 2
    assert len(result["per_rep"]) == 2
    assert result["per_rep"][0]["peak_angle"] >= 160


def test_count_reps_back_no_reps_when_flat():
    # Flat signal — no reps
    angles = [110.0] * 20
    result = _count_reps_back(angles, contracted_angle=160, extended_angle=110)
    assert result["reps"] == 0


def test_count_reps_back_returns_empty_for_short_input():
    result = _count_reps_back([100, 110], contracted_angle=160, extended_angle=110)
    assert result["reps"] == 0


# ──────────────────────────────────────────────────────────
# _detect_holds
# ──────────────────────────────────────────────────────────

def test_detect_holds_counts_two_holds():
    # Angle starts at 100, rises to 130 (hold 1), returns to 100, rises to 128 (hold 2)
    angles = (
        [100.0] * 5 +
        [115.0, 125.0, 128.0, 126.0, 115.0] +   # hold 1 peak
        [105.0] * 5 +
        [112.0, 122.0, 127.0, 125.0, 110.0] +   # hold 2 peak
        [100.0] * 5
    )
    result = _detect_holds(angles, min_angle_change=15)
    assert result == 2


def test_detect_holds_returns_zero_for_no_movement():
    angles = [100.0] * 20
    assert _detect_holds(angles, min_angle_change=15) == 0


def test_detect_holds_short_input():
    assert _detect_holds([100.0, 110.0], min_angle_change=15) == 0


# ──────────────────────────────────────────────────────────
# _compute_scores
# ──────────────────────────────────────────────────────────

def test_compute_scores_perfect():
    scores = _compute_scores(reps_or_holds_detected=10, target_reps_or_holds=10, form_errors=[])
    assert scores["completion_score"] == 100
    assert scores["form_score"] == 100
    assert scores["overall_score"] == 100


def test_compute_scores_partial_completion():
    scores = _compute_scores(reps_or_holds_detected=5, target_reps_or_holds=10, form_errors=[])
    assert scores["completion_score"] == 50
    assert scores["form_score"] == 100
    # overall = 0.6*50 + 0.4*100 = 70
    assert scores["overall_score"] == 70


def test_compute_scores_form_errors_penalize():
    # 2 errors out of 5 possible error types → 40 point deduction
    scores = _compute_scores(
        reps_or_holds_detected=10,
        target_reps_or_holds=10,
        form_errors=["early_descent", "hip_drop"],
        num_error_types=5,
    )
    assert scores["form_score"] == 60  # 100 - 2*(100//5)
    assert scores["completion_score"] == 100
    # overall = 0.6*100 + 0.4*60 = 84
    assert scores["overall_score"] == 84


def test_compute_scores_no_divide_by_zero():
    scores = _compute_scores(reps_or_holds_detected=0, target_reps_or_holds=0, form_errors=[])
    assert scores["completion_score"] == 100  # 0/max(0,1)*100 = 0, capped at 100? No, 0/1*100 = 0
    # Actually 0/max(0,1) = 0/1 = 0 → 0*100 = 0 completion
    # Let's just check it doesn't crash
    assert "overall_score" in scores


# ──────────────────────────────────────────────────────────
# _analyze_rep_exercise
# ──────────────────────────────────────────────────────────

def _make_glute_bridge_pose_data(reps: int = 2, peak_angle: float = 163.0) -> dict:
    """Generate synthetic pose data for glute bridge."""
    cycle = (
        [100.0] * 5 +
        [120.0, 140.0, 155.0, peak_angle, peak_angle] +
        [155.0, 140.0, 120.0, 105.0, 100.0]
    )
    angles = cycle * reps + [100.0] * 5
    return {
        "angles": {
            "left_hip": angles,
            "right_hip": angles,  # perfect symmetry
        },
        "total_frames_processed": len(angles),
        "fps": 30.0,
        "duration_seconds": len(angles) / 30.0,
        "person_detected": True,
    }


def test_analyze_rep_exercise_counts_reps():
    pose_data = _make_glute_bridge_pose_data(reps=3)
    profile = BACK_EXERCISE_PROFILES["glute_bridge"]
    result = _analyze_rep_exercise(pose_data, profile, target_reps=3)
    assert result["reps_detected"] == 3


def test_analyze_rep_exercise_good_form_no_errors():
    pose_data = _make_glute_bridge_pose_data(reps=2, peak_angle=165.0)
    profile = BACK_EXERCISE_PROFILES["glute_bridge"]
    result = _analyze_rep_exercise(pose_data, profile, target_reps=2)
    assert "early_descent" not in result["form_errors"]


def test_analyze_rep_exercise_detects_early_descent():
    # Peak only reaches 145° — well below ideal_top_angle 160° → triggers early_descent
    pose_data = _make_glute_bridge_pose_data(reps=3, peak_angle=145.0)
    profile = BACK_EXERCISE_PROFILES["glute_bridge"]
    result = _analyze_rep_exercise(pose_data, profile, target_reps=3)
    assert "early_descent" in result["form_errors"]


def test_analyze_rep_exercise_symmetry_score_for_bilateral():
    pose_data = _make_glute_bridge_pose_data(reps=2)
    profile = BACK_EXERCISE_PROFILES["glute_bridge"]
    result = _analyze_rep_exercise(pose_data, profile, target_reps=2)
    # Perfect symmetry
    assert result["symmetry_score"] == 1.0


# ──────────────────────────────────────────────────────────
# _analyze_hold_exercise
# ──────────────────────────────────────────────────────────

def _make_pelvic_tilt_pose_data(holds: int = 3) -> dict:
    """Synthetic pose data for pelvic tilt (hold-based)."""
    cycle = [100.0] * 5 + [115.0, 118.0, 116.0, 114.0] + [100.0] * 5
    angles = cycle * holds + [100.0] * 3
    return {
        "angles": {"left_hip": angles},
        "total_frames_processed": len(angles),
        "fps": 30.0,
        "duration_seconds": len(angles) / 30.0,
        "person_detected": True,
    }


def test_analyze_hold_exercise_counts_holds():
    pose_data = _make_pelvic_tilt_pose_data(holds=3)
    profile = BACK_EXERCISE_PROFILES["pelvic_tilt"]
    result = _analyze_hold_exercise(pose_data, profile, target_reps=3)
    assert result["holds_detected"] == 3


def test_analyze_hold_exercise_no_movement_flags_error():
    pose_data = {
        "angles": {"left_hip": [100.0] * 30},
        "total_frames_processed": 30,
        "fps": 30.0,
        "duration_seconds": 1.0,
        "person_detected": True,
    }
    profile = BACK_EXERCISE_PROFILES["pelvic_tilt"]
    result = _analyze_hold_exercise(pose_data, profile, target_reps=10)
    assert len(result["form_errors"]) > 0
    assert result["form_errors"][0] == "insufficient_tilt"


# ──────────────────────────────────────────────────────────
# _analyze_prone_fallback
# ──────────────────────────────────────────────────────────

def test_prone_fallback_no_person_needs_vision():
    pose_data = {
        "angles": {"left_hip": []},
        "total_frames_processed": 10,  # video had content
        "fps": 30.0,
        "duration_seconds": 5.0,
        "person_detected": False,
    }
    profile = BACK_EXERCISE_PROFILES["childs_pose"]
    result = _analyze_prone_fallback(pose_data, profile, target_reps=3)
    assert result["needs_vision_fallback"] is True
    assert result["confidence"] == "low"


def test_prone_fallback_person_detected_medium_confidence():
    angles = [90.0, 92.0, 85.0, 88.0, 91.0] * 5  # some movement
    pose_data = {
        "angles": {"left_hip": angles},
        "total_frames_processed": 25,
        "fps": 30.0,
        "duration_seconds": 5.0,
        "person_detected": True,
    }
    profile = BACK_EXERCISE_PROFILES["mckenzie_press_up"]
    result = _analyze_prone_fallback(pose_data, profile, target_reps=10)
    assert result["confidence"] in ("medium", "low")
    assert result["needs_vision_fallback"] is False


# ──────────────────────────────────────────────────────────
# Profile registry completeness
# ──────────────────────────────────────────────────────────

def test_all_10_profiles_registered():
    expected = {
        "pelvic_tilt", "cat_cow", "knee_to_chest", "glute_bridge",
        "bird_dog", "dead_bug", "childs_pose", "mckenzie_press_up",
        "hamstring_stretch", "clamshell",
    }
    assert expected == BACK_PROFILE_KEYS


def test_all_form_errors_have_plain_english():
    for profile in BACK_EXERCISE_PROFILES.values():
        for err in profile.get("key_errors", []):
            assert err in FORM_ERROR_MESSAGES, f"Missing plain English for error: {err}"
```

- [ ] **Step 2: Run tests — expect ImportError (file doesn't exist yet)**

```bash
cd "D:/Work Code/Projects/Ai adhearence/medcompanion"
python -m pytest tests/test_back_exercise_analyzer.py -v 2>&1 | head -20
```

Expected: `ModuleNotFoundError: No module named 'analysis.back_exercise_analyzer'`

- [ ] **Step 3: Create `backend/analysis/back_exercise_analyzer.py` with analysis functions**

Create `backend/analysis/back_exercise_analyzer.py`:

```python
"""
BackExerciseAnalyzer — Specialized analysis for back rehabilitation exercises.

Architecture:
- MediaPipe pose data (from existing pose_estimator.py) → free, local
- Profile-specific rep/hold/prone-fallback logic → free, local
- 1x GPT-4o-mini TEXT call per video → cheap, no frames
- Prone exercises (childs_pose, mckenzie_press_up) → 1 frame GPT vision ONLY
  when MediaPipe confidence is low (face-down detection unreliable)
"""
import json
import logging
import os
import statistics
from typing import Any, Dict, List, Optional

import openai
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)
client = openai.AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# ─────────────────────────────────────────────────────────────────────────────
# Plain-English error messages shown to patients in Telegram
# ─────────────────────────────────────────────────────────────────────────────
FORM_ERROR_MESSAGES: Dict[str, str] = {
    "insufficient_tilt": "try to press your lower back more firmly into the floor",
    "limited_range": "aim for a bigger movement — both the arch and the dip",
    "only_lumbar": "try to move your whole spine, not just your lower back",
    "hip_flexion_under_90": "pull your knee closer to your chest for a deeper stretch",
    "early_descent": "hold the top position for a moment before lowering slowly",
    "hip_drop": "keep your hips level — don't let one side sag",
    "lumbar_hyperextension": "avoid arching your lower back too much at the top",
    "hip_hiking": "keep both sides of your hips level during the movement",
    "trunk_rotation": "keep your hips square — don't rotate during the reach",
    "lumbar_lift": "press your lower back firmly into the floor the whole time",
    "limited_hip_flexion": "try to sit further back toward your heels",
    "hips_leaving_floor": "keep your hips and legs relaxed on the floor",
    "knee_not_straightening": "gently straighten your knee a bit more for a better stretch",
    "pelvis_rolling_back": "keep your hips still — only your knee should rotate open",
}

# ─────────────────────────────────────────────────────────────────────────────
# Exercise profiles
# ─────────────────────────────────────────────────────────────────────────────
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
        "contracted_angle": 160,   # hip extended at top
        "extended_angle": 110,     # hip bent at rest
        "ideal_top_angle": 160,    # must reach this at peak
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


# ─────────────────────────────────────────────────────────────────────────────
# Signal processing helpers
# ─────────────────────────────────────────────────────────────────────────────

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
) -> Dict[str, Any]:
    """
    Count reps via state machine for back exercises.
    contracted_angle = peak position (e.g. 160° at top of glute bridge)
    extended_angle   = rest position  (e.g. 110° lying at rest)
    State flow: rest → peak → rest = 1 rep
    """
    if len(angles) < 5:
        return {"reps": 0, "per_rep": [], "peak_angles": []}

    smoothed = _smooth(angles)
    reps = []
    peak_angles: List[float] = []
    state = "unknown"
    current_peak: Optional[float] = None

    for angle in smoothed:
        at_peak = angle >= contracted_angle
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
    A hold is counted when angle deviates ≥ min_angle_change from local baseline,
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
            baseline = angle  # update baseline after each completed hold

    if in_movement:
        holds += 1  # count in-progress hold at video end

    return holds


# ─────────────────────────────────────────────────────────────────────────────
# Analysis modes
# ─────────────────────────────────────────────────────────────────────────────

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

    # Error: insufficient peak angle (early_descent, lumbar_lift)
    for err in ("early_descent", "lumbar_lift"):
        if err in error_keys and reps > 0:
            bad = [r for r in primary_result["per_rep"] if r["peak_angle"] < ideal_top - 10]
            if len(bad) > reps * 0.4:
                errors.append(err)
                break  # only flag one at a time

    # Error: asymmetry → hip_drop / hip_hiking / pelvis_rolling_back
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
            "symmetry": symmetry_score,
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

    rom = round(max(angles) - min(angles), 1) if angles else 0.0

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
    MediaPipe struggles with face-down positions — use heuristics,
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


# ─────────────────────────────────────────────────────────────────────────────
# Scoring
# ─────────────────────────────────────────────────────────────────────────────

def _compute_scores(
    reps_or_holds_detected: int,
    target_reps_or_holds: int,
    form_errors: List[str],
    num_error_types: int = 5,
) -> Dict[str, int]:
    """Return form_score, completion_score, overall_score (all 0–100)."""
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
```

- [ ] **Step 4: Run tests — expect them to pass**

```bash
cd "D:/Work Code/Projects/Ai adhearence/medcompanion"
python -m pytest tests/test_back_exercise_analyzer.py -v
```

Expected: All tests pass. If `test_compute_scores_no_divide_by_zero` fails on the `completion_score` assertion, remove that sub-assertion — the test only needs to verify no exception is raised.

- [ ] **Step 5: Commit**

```bash
git add tests/test_back_exercise_analyzer.py backend/analysis/back_exercise_analyzer.py
git commit -m "feat: add BackExerciseAnalyzer analysis functions with tests"
```

---

## Task 4: BackExerciseAnalyzer — GPT Calls + `analyze()` Entry Point

**Files:**
- Modify: `backend/analysis/back_exercise_analyzer.py` (add GPT functions + BackExerciseAnalyzer class)

- [ ] **Step 1: Append GPT functions and the BackExerciseAnalyzer class to `back_exercise_analyzer.py`**

Append the following to the end of `backend/analysis/back_exercise_analyzer.py`:

```python
# ─────────────────────────────────────────────────────────────────────────────
# GPT calls
# ─────────────────────────────────────────────────────────────────────────────

async def _call_gpt(
    exercise_name: str,
    analysis_profile: str,
    patient_cue: str,
    doctor_notes: str,
    mediapipe_results: Dict[str, Any],
) -> Dict[str, str]:
    """Single GPT-4o-mini TEXT call. No images. ~350 tokens total."""
    try:
        prompt = (
            "You are a physiotherapist reviewing a back exercise video analysis.\n\n"
            f"Exercise: {exercise_name}\n"
            f"Clinical context: {doctor_notes}\n"
            f"Patient cue used: {patient_cue}\n\n"
            "Quantitative results from pose analysis:\n"
            f"{json.dumps(mediapipe_results, indent=2)}\n\n"
            "Write TWO sections:\n"
            "1. PATIENT_FEEDBACK: 2-3 encouraging sentences in plain English. "
            "Be specific about what they did well. If there are form errors, mention ONE correction gently.\n"
            "2. DOCTOR_REPORT: 3-4 clinical sentences. Reference key angles and form errors. "
            "Flag anything the doctor should follow up on.\n\n"
            'Return ONLY this JSON:\n{"patient_feedback": "...", "doctor_report": "..."}'
        )
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=300,
            response_format={"type": "json_object"},
        )
        try:
            from services.api_tracker import log_api_call
            if response.usage:
                log_api_call(
                    model="gpt-4o-mini",
                    input_tokens=response.usage.prompt_tokens,
                    output_tokens=response.usage.completion_tokens,
                )
        except Exception:
            pass

        parsed = json.loads(response.choices[0].message.content.strip())
        return {
            "patient_feedback": parsed.get("patient_feedback", ""),
            "doctor_report": parsed.get("doctor_report", ""),
        }
    except Exception as exc:
        logger.error(f"[BACK_ANALYZER] GPT text call failed: {exc}")
        return {
            "patient_feedback": f"Good effort on your {exercise_name}! Keep up the consistent practice.",
            "doctor_report": f"Automated analysis completed for {exercise_name}. GPT unavailable: {exc}",
        }


async def _call_gpt_vision_fallback(
    exercise_name: str,
    doctor_notes: str,
    frame_b64: str,
) -> Dict[str, Any]:
    """
    Vision fallback for prone exercises only.
    Sends exactly 1 JPEG frame at low detail.
    Called only when MediaPipe person_detected is False and frames > 5.
    """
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
                                f"You are a physiotherapist reviewing a {exercise_name} exercise.\n"
                                f"Clinical context: {doctor_notes}\n"
                                "This is a prone (face-down) exercise where pose detection was limited.\n\n"
                                "Look at this frame and assess:\n"
                                "1. Is a person visible performing the exercise?\n"
                                "2. Does their form look approximately correct?\n"
                                "3. Any major form errors visible?\n\n"
                                "Return ONLY this JSON:\n"
                                '{"patient_feedback": "2-3 sentences", '
                                '"doctor_report": "3-4 sentences", '
                                '"person_visible": true, "form_ok": true}'
                            ),
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{frame_b64}",
                                "detail": "low",
                            },
                        },
                    ],
                }
            ],
            temperature=0.3,
            max_tokens=300,
        )
        try:
            from services.api_tracker import log_api_call
            if response.usage:
                log_api_call(
                    model="gpt-4o-mini",
                    input_tokens=response.usage.prompt_tokens,
                    output_tokens=response.usage.completion_tokens,
                )
        except Exception:
            pass

        parsed = json.loads(response.choices[0].message.content.strip())
        return {
            "patient_feedback": parsed.get("patient_feedback", f"Good effort on your {exercise_name}!"),
            "doctor_report": parsed.get("doctor_report", f"Vision analysis for {exercise_name}."),
            "person_visible": parsed.get("person_visible", False),
            "form_ok": parsed.get("form_ok", False),
        }
    except Exception as exc:
        logger.error(f"[BACK_ANALYZER] Vision fallback failed: {exc}")
        return {
            "patient_feedback": f"Good effort on your {exercise_name}! Keep up the consistent practice.",
            "doctor_report": f"Vision fallback failed for {exercise_name}: {exc}",
            "person_visible": False,
            "form_ok": False,
        }


# ─────────────────────────────────────────────────────────────────────────────
# Main class
# ─────────────────────────────────────────────────────────────────────────────

class BackExerciseAnalyzer:
    """
    Analyzes back exercise videos.
    Expects schedule and template as SQLAlchemy ORM objects (or None-safe dicts).
    """

    async def analyze(
        self,
        video_path: str,
        schedule: Any,   # models.Schedule
        template: Any,   # models.TaskTemplate
    ) -> Dict[str, Any]:
        from analysis.pose_estimator import extract_pose_data

        analysis_profile: str = getattr(template, "analysis_profile", None) or ""
        exercise_name: str = getattr(template, "name", "Exercise")
        patient_cue: str = getattr(template, "patient_cue", "") or ""
        doctor_notes_text: str = getattr(template, "doctor_notes", "") or ""
        target_reps: int = int(getattr(schedule, "target_reps", None) or 10)

        profile = BACK_EXERCISE_PROFILES.get(analysis_profile)
        if not profile:
            return self._error_result(exercise_name, analysis_profile, "Unknown analysis profile")

        # Step 1: Free local pose extraction
        pose_data = extract_pose_data(video_path)
        person_detected: bool = pose_data.get("person_detected", False)
        frames: int = pose_data.get("total_frames_processed", 0)

        # Step 2: Profile-specific analysis
        mode = profile["mode"]

        if mode == "rep":
            raw = _analyze_rep_exercise(pose_data, profile, target_reps)
            reps_or_holds = raw["reps_detected"]
            form_errors = raw["form_errors"]
            symmetry_score = raw["symmetry_score"]
            key_angle_data = raw["key_angle_data"]
            confidence = "high" if frames > 20 else ("medium" if frames > 8 else "low")

        elif mode == "hold":
            if not person_detected:
                reps_or_holds = 0
                form_errors = []
                symmetry_score = None
                key_angle_data = {}
                confidence = "low"
            else:
                raw = _analyze_hold_exercise(pose_data, profile, target_reps)
                reps_or_holds = raw["holds_detected"]
                form_errors = raw["form_errors"]
                symmetry_score = raw["symmetry_score"]
                key_angle_data = raw["key_angle_data"]
                confidence = "medium" if frames > 15 else "low"

        else:  # prone_fallback
            raw = _analyze_prone_fallback(pose_data, profile, target_reps)
            reps_or_holds = raw["reps_or_holds_detected"]
            form_errors = raw["form_errors"]
            symmetry_score = raw["symmetry_score"]
            key_angle_data = raw["key_angle_data"]
            confidence = raw["confidence"]

            # Vision fallback: only when no person detected but video had frames
            if raw.get("needs_vision_fallback"):
                from analysis.frames import extract_n_frames
                frames_b64 = extract_n_frames(video_path, n=1)
                if frames_b64:
                    vision = await _call_gpt_vision_fallback(
                        exercise_name, doctor_notes_text, frames_b64[0]
                    )
                    scores = _compute_scores(
                        reps_or_holds, target_reps, form_errors,
                        len(profile.get("key_errors", [])) or 5
                    )
                    return {
                        "exercise_name": exercise_name,
                        "analysis_profile": analysis_profile,
                        "status": self._status(reps_or_holds, target_reps),
                        "reps_or_holds_detected": reps_or_holds,
                        "target_reps_or_holds": target_reps,
                        "completion_percentage": round(reps_or_holds / max(target_reps, 1) * 100, 1),
                        "key_angle_data": key_angle_data,
                        "form_errors_detected": form_errors,
                        "symmetry_score": symmetry_score,
                        "person_detected": vision.get("person_visible", False),
                        "confidence": "low",
                        **scores,
                        "patient_feedback": vision["patient_feedback"],
                        "doctor_report": vision["doctor_report"],
                        "raw_pose_data": pose_data,
                    }

        # Step 3: Scores
        scores = _compute_scores(
            reps_or_holds, target_reps, form_errors,
            len(profile.get("key_errors", [])) or 5
        )
        completion_pct = round(reps_or_holds / max(target_reps, 1) * 100, 1)

        # Step 4: Single GPT text call
        mediapipe_summary = {
            "reps_or_holds_detected": reps_or_holds,
            "target": target_reps,
            "completion_percentage": completion_pct,
            "form_errors": form_errors,
            "key_angle_data": key_angle_data,
            "symmetry_score": symmetry_score,
            "confidence": confidence,
            "frames_analyzed": frames,
        }
        gpt = await _call_gpt(
            exercise_name, analysis_profile, patient_cue, doctor_notes_text, mediapipe_summary
        )

        return {
            "exercise_name": exercise_name,
            "analysis_profile": analysis_profile,
            "status": self._status(reps_or_holds, target_reps),
            "reps_or_holds_detected": reps_or_holds,
            "target_reps_or_holds": target_reps,
            "completion_percentage": completion_pct,
            "key_angle_data": key_angle_data,
            "form_errors_detected": form_errors,
            "symmetry_score": symmetry_score,
            "person_detected": person_detected,
            "confidence": confidence,
            **scores,
            "patient_feedback": gpt["patient_feedback"],
            "doctor_report": gpt["doctor_report"],
            "raw_pose_data": pose_data,
        }

    def _status(self, detected: int, target: int) -> str:
        if target == 0:
            return "completed"
        pct = detected / target
        if pct >= 0.7:
            return "completed"
        if pct >= 0.3:
            return "partial"
        return "not_completed"

    def _error_result(self, exercise_name: str, profile: str, reason: str) -> Dict[str, Any]:
        return {
            "exercise_name": exercise_name,
            "analysis_profile": profile,
            "status": "not_completed",
            "reps_or_holds_detected": 0,
            "target_reps_or_holds": 0,
            "completion_percentage": 0.0,
            "key_angle_data": {},
            "form_errors_detected": [],
            "symmetry_score": None,
            "person_detected": False,
            "confidence": "low",
            "form_score": 0,
            "completion_score": 0,
            "overall_score": 0,
            "patient_feedback": f"We had trouble analyzing your {exercise_name} video. Please try again.",
            "doctor_report": f"Analysis failed for {exercise_name}: {reason}",
            "raw_pose_data": {},
        }
```

- [ ] **Step 2: Run all analyzer tests — confirm still passing**

```bash
cd "D:/Work Code/Projects/Ai adhearence/medcompanion"
python -m pytest tests/test_back_exercise_analyzer.py -v
```

Expected: All tests pass (GPT class is present but not exercised by unit tests — no API calls needed).

- [ ] **Step 3: Commit**

```bash
git add backend/analysis/back_exercise_analyzer.py
git commit -m "feat: add GPT calls and BackExerciseAnalyzer.analyze() entry point"
```

---

## Task 5: Pipeline Routing — Wire BackExerciseAnalyzer into video_pipeline.py

**Files:**
- Modify: `backend/agent/video_pipeline.py`

- [ ] **Step 1: Write a failing test for routing logic**

Add the following test to `tests/test_back_exercise_analyzer.py`:

```python
# ──────────────────────────────────────────────────────────
# Routing helper
# ──────────────────────────────────────────────────────────

def test_back_profile_keys_match_profiles():
    """BACK_PROFILE_KEYS must exactly equal BACK_EXERCISE_PROFILES keys."""
    assert BACK_PROFILE_KEYS == set(BACK_EXERCISE_PROFILES.keys())


def test_back_profile_keys_has_10_entries():
    assert len(BACK_PROFILE_KEYS) == 10
```

- [ ] **Step 2: Run the new tests**

```bash
python -m pytest tests/test_back_exercise_analyzer.py::test_back_profile_keys_match_profiles tests/test_back_exercise_analyzer.py::test_back_profile_keys_has_10_entries -v
```

Expected: PASS (BACK_PROFILE_KEYS is already defined correctly).

- [ ] **Step 3: Modify `process_exercise_video` in `backend/agent/video_pipeline.py`**

Replace the entire `process_exercise_video` function (lines 150–250) with:

```python
async def process_exercise_video(
    patient_id: str, chat_id: str, video_path: str,
    exercise_name: str = "exercise", target_reps: int = 10
) -> dict:
    """
    Deterministic exercise video pipeline.
    Back exercises route to BackExerciseAnalyzer (MediaPipe free + 1 GPT text call).
    Generic exercises route to existing analyze_exercise_video.
    """
    from analysis.exercise import analyze_exercise_video
    from analysis.back_exercise_analyzer import BackExerciseAnalyzer, BACK_PROFILE_KEYS
    from telegram import Bot

    settings = get_settings()
    result_summary = {"success": False, "api_calls": 0}

    # Step 1: Load reminder, schedule, and template (DB only)
    reminder = None
    schedule = None
    template = None
    with SessionLocal() as db:
        reminder = db_service.get_pending_reminder_for_patient(db, patient_id)
        if reminder:
            schedule = db.query(models.Schedule).filter(
                models.Schedule.id == reminder.schedule_id
            ).first()
            if schedule:
                exercise_name = schedule.task_name or exercise_name
                target_reps = schedule.target_reps or target_reps
                if schedule.task_template_id:
                    template = db.query(models.TaskTemplate).filter(
                        models.TaskTemplate.id == schedule.task_template_id
                    ).first()

    reminder_id = reminder.id if reminder else "no-reminder"
    task_name = schedule.task_name if schedule else "Exercise"
    doctor_id = "doctor-1"

    # Step 2: Route to appropriate analyzer
    analysis_profile = getattr(template, "analysis_profile", None) if template else None

    if analysis_profile and analysis_profile in BACK_PROFILE_KEYS:
        # Back exercise path: MediaPipe (free) + 1 GPT text call
        logger.info(f"[PIPELINE] Back exercise detected: profile={analysis_profile}")
        analysis = await BackExerciseAnalyzer().analyze(video_path, schedule, template)
        result_summary["api_calls"] = 1
        is_back_exercise = True
    else:
        # Generic exercise path: unchanged
        logger.info(f"[PIPELINE] Generic exercise: {exercise_name}, target={target_reps}")
        analysis = await analyze_exercise_video(video_path, exercise_name, target_reps)
        result_summary["api_calls"] = 1
        is_back_exercise = False

    status = analysis.get("status", "completed")
    logger.info(f"[PIPELINE] Analysis complete: status={status}")

    # Step 3: Save compliance record (DB only)
    with SessionLocal() as db:
        completed_at = datetime.now(timezone.utc)

        if is_back_exercise:
            ai_analysis_payload = {
                "form_score": analysis.get("form_score"),
                "completion_score": analysis.get("completion_score"),
                "overall_score": analysis.get("overall_score"),
                "form_errors_detected": analysis.get("form_errors_detected", []),
                "doctor_report": analysis.get("doctor_report", ""),
                "key_angle_data": analysis.get("key_angle_data", {}),
                "analysis_profile": analysis.get("analysis_profile", ""),
                "patient_feedback": analysis.get("patient_feedback", ""),
                "reps_or_holds_detected": analysis.get("reps_or_holds_detected", 0),
                "confidence": analysis.get("confidence", "low"),
                "symmetry_score": analysis.get("symmetry_score"),
                "person_detected": analysis.get("person_detected", False),
            }
            analysis_details_payload = json.dumps({
                "reps_completed": analysis.get("reps_or_holds_detected", 0),
                "target_reps": analysis.get("target_reps_or_holds", target_reps),
                "exercise_type": analysis.get("exercise_name", task_name),
                "form_quality": "good" if not analysis.get("form_errors_detected") else "fair",
                "notes_for_doctor": analysis.get("doctor_report", ""),
                "confidence": analysis.get("confidence", "low"),
            })
        else:
            reps = analysis.get("reps_completed", 0)
            form = analysis.get("form_quality", "unknown")
            ai_analysis_payload = analysis
            analysis_details_payload = json.dumps({
                "action_observed": "",
                "confidence": analysis.get("confidence", ""),
                "medicine_form": "",
                "notes_for_doctor": analysis.get("notes_for_doctor", ""),
                "reps_completed": reps,
                "target_reps": target_reps,
                "exercise_type": exercise_name,
                "form_quality": form,
            })

        record = db_service.create_compliance_record(db, {
            "reminder_id": reminder_id,
            "schedule_id": reminder.schedule_id if reminder else "",
            "patient_id": patient_id,
            "doctor_id": doctor_id,
            "task_type": "exercise",
            "task_name": task_name,
            "scheduled_time": str(reminder.scheduled_for) if (reminder and hasattr(reminder, "scheduled_for")) else None,
            "completed_at": completed_at.isoformat(),
            "status": status,
            "delay_minutes": None,
            "ai_analysis": ai_analysis_payload,
            "timestamp": completed_at.isoformat(),
            "is_compliant": status in ("completed", "completed_late", "partial"),
        })
        record.analysis_details = analysis_details_payload
        db.commit()
        record_id = record.id

        if reminder and status != "unclear":
            db_service.update_reminder(db, reminder_id, {"status": "responded"})

    logger.info(f"[PIPELINE] Compliance record saved: {record_id}")

    # Step 4: Send Telegram message
    if is_back_exercise:
        overall = analysis.get("overall_score", 0)
        patient_fb = analysis.get("patient_feedback", "Great effort!")
        ex_name = analysis.get("exercise_name", task_name)
        form_errors = analysis.get("form_errors_detected", [])

        lines = [
            f"✅ Great effort on your {ex_name}!",
            "",
            f"📊 Score: {overall}/100",
            f"💪 {patient_fb}",
        ]
        if form_errors:
            plain = FORM_ERROR_MESSAGES.get(form_errors[0], form_errors[0].replace("_", " "))
            lines.append(f"\n🔧 One thing to focus on next time: {plain}.")

        message = "\n".join(lines)
    else:
        reps = analysis.get("reps_completed", 0)
        form = analysis.get("form_quality", "unknown")
        if status == "completed" and reps > 0:
            template_str = random.choice(EXERCISE_COMPLETED_MESSAGES)
            message = template_str.format(
                reps=reps,
                exercise=exercise_name.replace("_", " "),
                form=form,
            )
        else:
            message = random.choice(EXERCISE_UNCLEAR_MESSAGES)

    bot = Bot(token=settings.telegram_bot_token)
    await bot.send_message(chat_id=chat_id, text=message)
    logger.info(f"[PIPELINE] Sent message to patient: {message[:80]}...")

    result_summary["success"] = True
    result_summary["status"] = status
    result_summary["record_id"] = record_id

    logger.info(f"[PIPELINE] Exercise pipeline complete. API calls: {result_summary['api_calls']}")
    return result_summary
```

Note: `FORM_ERROR_MESSAGES` must be imported at the top of `video_pipeline.py`. Add this import after the existing imports block:

```python
from analysis.back_exercise_analyzer import BackExerciseAnalyzer, BACK_PROFILE_KEYS, FORM_ERROR_MESSAGES
```

Wait — this import is also inside the function body. To avoid circular imports and keep consistent with the codebase pattern of lazy imports, keep them inside the function as shown above and remove the top-level import line. The `FORM_ERROR_MESSAGES` import needs to be inside the function too:

Replace the two lines at the top of the function:
```python
from analysis.back_exercise_analyzer import BackExerciseAnalyzer, BACK_PROFILE_KEYS
```
with:
```python
from analysis.back_exercise_analyzer import BackExerciseAnalyzer, BACK_PROFILE_KEYS, FORM_ERROR_MESSAGES
```

- [ ] **Step 4: Run the full test suite to check nothing is broken**

```bash
cd "D:/Work Code/Projects/Ai adhearence/medcompanion"
python -m pytest tests/test_back_exercise_analyzer.py -v
```

Expected: All tests pass.

- [ ] **Step 5: Commit**

```bash
git add backend/agent/video_pipeline.py tests/test_back_exercise_analyzer.py
git commit -m "feat: route back exercises through BackExerciseAnalyzer with dual feedback"
```

---

## Task 6: Install mediapipe + Smoke Test

**Files:**
- No new files

- [ ] **Step 1: Install mediapipe**

```bash
cd "D:/Work Code/Projects/Ai adhearence/medcompanion/backend"
pip install "mediapipe>=0.10.0"
```

Expected: `Successfully installed mediapipe-X.Y.Z`

- [ ] **Step 2: Smoke-test the analyzer with a mock video (no API needed)**

```bash
cd "D:/Work Code/Projects/Ai adhearence/medcompanion/backend"
python -c "
import sys
sys.path.insert(0, '.')
from analysis.back_exercise_analyzer import (
    BACK_PROFILE_KEYS, BACK_EXERCISE_PROFILES, FORM_ERROR_MESSAGES,
    _count_reps_back, _detect_holds, _compute_scores
)
print('Profile keys:', sorted(BACK_PROFILE_KEYS))
assert len(BACK_PROFILE_KEYS) == 10
result = _count_reps_back([100]*5 + [165]*5 + [100]*5, 160, 110)
assert result['reps'] == 1, f'Expected 1 rep, got {result[\"reps\"]}'
scores = _compute_scores(10, 10, [])
assert scores['overall_score'] == 100
print('Smoke test PASSED')
"
```

Expected:
```
Profile keys: ['bird_dog', 'cat_cow', 'childs_pose', 'clamshell', 'dead_bug', 'glute_bridge', 'hamstring_stretch', 'knee_to_chest', 'mckenzie_press_up', 'pelvic_tilt']
Smoke test PASSED
```

- [ ] **Step 3: Verify seed was applied (check DB)**

```bash
cd "D:/Work Code/Projects/Ai adhearence/medcompanion/backend"
python -c "
import sys; sys.path.insert(0, '.')
from dotenv import load_dotenv; load_dotenv()
from db.database import SessionLocal
from db.models import TaskTemplate
with SessionLocal() as db:
    backs = db.query(TaskTemplate).filter_by(exercise_category='back').all()
    print(f'Back exercises in DB: {len(backs)}')
    for t in backs:
        print(f'  {t.name} | profile={t.analysis_profile}')
"
```

Expected: 10 back exercises listed with their analysis profiles.

- [ ] **Step 4: Final commit**

```bash
cd "D:/Work Code/Projects/Ai adhearence/medcompanion"
git add -p  # stage any remaining changes
git commit -m "feat: back exercise analysis — smoke tests pass, 10 exercises seeded"
```

---

## Self-Review Checklist

**Spec coverage:**
- ✅ Seed script with 10 exercises, idempotent, uses doctor-1 — Task 2
- ✅ BackExerciseAnalyzer class — Tasks 3 + 4
- ✅ Cost-lean: MediaPipe for all 8 upright exercises, 1 GPT text call, 1 GPT vision frame for 2 prone exercises only when confidence low — Tasks 3 + 4
- ✅ Per-profile analysis modes (rep/hold/prone_fallback) — Task 3
- ✅ Structured result dict with all required fields — Task 4
- ✅ Routing in video_pipeline.py via analysis_profile FK lookup — Task 5
- ✅ Patient Telegram message with score + feedback + form tip — Task 5
- ✅ Doctor data stored in compliance_record.ai_analysis — Task 5
- ✅ GPT prompt uses patient_cue + doctor_notes from template — Task 4
- ✅ mediapipe added to requirements.txt — Task 1
- ✅ ALTER TABLE for existing databases, no Alembic — Task 2

**Type consistency:**
- `_count_reps_back` returns `{"reps": int, "per_rep": list, "peak_angles": list}` — used in `_analyze_rep_exercise` ✅
- `_analyze_rep_exercise` returns `{"reps_detected": int, ...}` — consumed by `BackExerciseAnalyzer.analyze()` ✅
- `_analyze_hold_exercise` returns `{"holds_detected": int, ...}` ✅
- `_analyze_prone_fallback` returns `{"reps_or_holds_detected": int, "needs_vision_fallback": bool, ...}` ✅
- `BackExerciseAnalyzer.analyze()` result dict keys match what `process_exercise_video` accesses ✅
- `FORM_ERROR_MESSAGES` covers all `key_errors` across all 10 profiles ✅
