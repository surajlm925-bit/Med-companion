# Back Exercise Specialization — Design Spec
**Date:** 2026-03-30
**Status:** Approved
**Project:** MedCompanion — AI Patient Compliance Agent

---

## 1. Overview

Add specialized back exercise analysis to MedCompanion. Patients submit exercise videos via Telegram; the system uses MediaPipe for all quantitative measurement (free, local) and one GPT-4o-mini text call per video to generate human-readable feedback. Results are split into a patient-facing Telegram message and a doctor-facing clinical report stored in the compliance record.

---

## 2. Scope

### In scope
- 10 back exercise templates seeded into `task_templates`
- `BackExerciseAnalyzer` class with per-profile biomechanical analysis
- Routing in `video_pipeline.py` to direct back exercises to the new analyzer
- Dual feedback: patient Telegram message + doctor report in compliance record
- Schema additions to `TaskTemplate` (5 new columns + `target_joints`)
- `mediapipe` added to `requirements.txt`

### Out of scope
- Frontend changes (doctor dashboard already renders `ai_analysis` JSON)
- New API endpoints
- Changes to medicine analysis pipeline
- Changes to existing generic exercise profiles

---

## 3. Schema Changes

### 3.1 `task_templates` — New Columns

| Column | SQLAlchemy Type | Nullable | Purpose |
|---|---|---|---|
| `instruction_video_url` | `String` | Yes | YouTube reference URL |
| `exercise_category` | `String` | Yes | `"back"` for all seeded exercises |
| `analysis_profile` | `String` | Yes | Key linking template to analyzer profile |
| `patient_cue` | `Text` | Yes | Plain-English coaching cue |
| `doctor_notes` | `Text` | Yes | Clinical context injected into GPT prompt |
| `target_joints` | `JSON` | Yes | List of joint names, e.g. `["hip", "lumbar"]` |

### 3.2 No `Schedule` Schema Change

`Schedule` already has `task_template_id` FK. At analysis time, the pipeline loads the template via this FK to retrieve `analysis_profile` and clinical context. No data duplication.

### 3.3 Migration Strategy

No Alembic. The seed script (`backend/scripts/seed_back_exercises.py`) runs `PRAGMA table_info(task_templates)` to identify missing columns and issues `ALTER TABLE ... ADD COLUMN` only for those missing. Safe to run on existing databases. `Base.metadata.create_all()` handles fresh databases automatically after ORM model is updated.

---

## 4. Seed Script

**File:** `backend/scripts/seed_back_exercises.py`

- `doctor_id = "doctor-1"` (hardcoded POC doctor)
- Idempotent: checks by `name` before inserting, prints `[INSERTED]` / `[SKIPPED]`
- Runs ALTER TABLE for each of the 6 new columns if not present
- Inserts all 10 back exercises defined in the prompt

**Run:** `cd backend && python scripts/seed_back_exercises.py`

---

## 5. BackExerciseAnalyzer

**File:** `backend/analysis/back_exercise_analyzer.py`

### 5.1 Analysis Flow

```
video_path
    │
    ▼
extract_pose_data()          ← existing pose_estimator.py (free, local)
    │
    ▼
profile_dispatch(analysis_profile)
    │
    ├── mode == "rep"         → rep state machine (hip/shoulder angles)
    ├── mode == "hold"        → hold detector (angle variance + duration)
    └── mode == "prone_fallback"
            │
            ├── person present + movement detected → heuristic score
            └── confidence low → extract_n_frames(n=1) + GPT vision (1 frame)
    │
    ▼
score_computation()
    │   form_score:        0-100, penalty per error type
    │   completion_score:  reps_detected / target * 100
    │   overall_score:     0.6 * completion + 0.4 * form
    │
    ▼
gpt_text_call()              ← 1x GPT-4o-mini, text only, ~350 tokens total
    │   input:  mediapipe_results JSON + exercise_name + patient_cue + doctor_notes
    │   output: {"patient_feedback": "...", "doctor_report": "..."}
    │
    ▼
structured result dict
```

### 5.2 Exercise Profiles

| analysis_profile | mode | primary_joint | key_errors | bilateral |
|---|---|---|---|---|
| `pelvic_tilt` | hold | left_hip | insufficient_tilt | No |
| `cat_cow` | hold | left_hip | limited_range, only_lumbar | No |
| `knee_to_chest` | hold | left_hip | hip_flexion_under_90 | No |
| `glute_bridge` | rep | left_hip | early_descent, hip_drop, lumbar_hyperextension | Yes |
| `bird_dog` | rep | left_hip | hip_hiking, trunk_rotation | Yes |
| `dead_bug` | rep | left_hip | lumbar_lift | Yes |
| `childs_pose` | prone_fallback | — | limited_hip_flexion | No |
| `mckenzie_press_up` | prone_fallback | — | hips_leaving_floor | No |
| `hamstring_stretch` | hold | left_knee | knee_not_straightening | No |
| `clamshell` | rep | left_hip | pelvis_rolling_back | Yes |

### 5.3 Return Structure

```python
{
    "exercise_name": str,
    "analysis_profile": str,
    "status": "completed" | "partial" | "not_completed",
    "reps_or_holds_detected": int,
    "target_reps_or_holds": int,
    "completion_percentage": float,
    "key_angle_data": dict,
    "form_errors_detected": list[str],
    "symmetry_score": float,        # 0-1; null if not bilateral
    "person_detected": bool,
    "confidence": "high" | "medium" | "low",
    "form_score": int,              # 0-100
    "completion_score": int,        # 0-100
    "overall_score": int,           # 60% completion + 40% form
    "patient_feedback": str,
    "doctor_report": str,
    "raw_pose_data": dict
}
```

### 5.4 GPT Prompt Structure

Single text call, no images (except prone fallback):

```
You are a physiotherapist reviewing a back exercise video analysis.

Exercise: {exercise_name}
Clinical context: {doctor_notes}
Patient cue used: {patient_cue}

Quantitative results from pose analysis:
{json.dumps(mediapipe_results, indent=2)}

Write TWO sections:
1. PATIENT_FEEDBACK: 2-3 encouraging sentences in plain English. Be specific about
   what they did well. If there are form errors, mention ONE correction gently.
2. DOCTOR_REPORT: 3-4 clinical sentences. Reference key angles and form errors.
   Flag anything the doctor should follow up on.

Return ONLY this JSON:
{"patient_feedback": "...", "doctor_report": "..."}
```

---

## 6. Pipeline Routing

**File:** `backend/agent/video_pipeline.py` — modify `process_exercise_video()`

```python
BACK_EXERCISE_PROFILES = {
    "pelvic_tilt", "cat_cow", "knee_to_chest", "glute_bridge",
    "bird_dog", "dead_bug", "childs_pose", "mckenzie_press_up",
    "hamstring_stretch", "clamshell"
}

# After loading schedule from DB:
template = db.get(TaskTemplate, schedule.task_template_id)
analysis_profile = template.analysis_profile if template else None

if analysis_profile in BACK_EXERCISE_PROFILES:
    result = await BackExerciseAnalyzer().analyze(
        video_path, schedule, template
    )
else:
    # existing generic exercise analysis (unchanged)
```

---

## 7. Telegram Response

**Patient message** (sent immediately after analysis):
```
✅ Great effort on your {exercise_name}!

📊 Score: {overall_score}/100
💪 {patient_feedback}

🔧 One thing to focus on next time: {FORM_ERROR_MESSAGES[form_errors[0]]}
    ← omitted if form_errors_detected is empty
    ← FORM_ERROR_MESSAGES is a dict in back_exercise_analyzer.py mapping
      error codes to human-readable strings, e.g.
      {"early_descent": "lower down more slowly before your hips are fully extended",
       "pelvis_rolling_back": "keep your hips still — only your knee should move",
       "lumbar_lift": "press your lower back firmly into the floor throughout"}
```

**Doctor data** (stored in `compliance_record.ai_analysis`):
```json
{
  "form_score": 78,
  "completion_score": 100,
  "overall_score": 84,
  "form_errors_detected": ["early_descent"],
  "doctor_report": "...",
  "key_angle_data": {"hip_angle_at_top": 154, "symmetry": 0.94},
  "analysis_profile": "glute_bridge",
  "patient_feedback": "...",
  "reps_or_holds_detected": 12,
  "confidence": "high"
}
```

No frontend changes needed — the doctor dashboard already renders `ai_analysis` JSON in the compliance view.

---

## 8. Dependencies

Add to `backend/requirements.txt`:
```
mediapipe>=0.10.0
```

(Already used by `pose_estimator.py` via the landmarker task file; this pins the major version range explicitly. Exact version resolved by pip at install time.)

---

## 9. Files Created / Modified

| Action | File |
|---|---|
| **Create** | `backend/scripts/seed_back_exercises.py` |
| **Create** | `backend/analysis/back_exercise_analyzer.py` |
| **Modify** | `backend/db/models.py` — add 6 columns to `TaskTemplate` |
| **Modify** | `backend/agent/video_pipeline.py` — routing + dual feedback |
| **Modify** | `backend/requirements.txt` — add mediapipe |

---

## 10. Constraints

- Zero new pip packages beyond mediapipe
- SQLite only — no Alembic, use raw ALTER TABLE with existence check
- GPT calls: 1 text call per video for 8 exercises; 1 frame vision call for 2 prone exercises (childs_pose, mckenzie_press_up) only when heuristic confidence is low
- Seed must be idempotent and safe to re-run
- All existing exercise analysis paths unchanged
