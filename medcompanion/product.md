
I'll analyze the codebase to create a comprehensive product document. Let me start by exploring the key components across the backend, frontend, and overall architecture.


Let me read the actual backend files and explore the codebase structure:


Now let me explore the API endpoints, agent logic, and analysis modules:


Let me continue exploring the analysis and scheduler modules:


Let me read the frontend components and agent tools:


Perfect! Now I have a comprehensive understanding of the codebase. Let me create a detailed product document for you.

## **MedCompanion - Comprehensive Product Documentation**

Based on my analysis of the codebase, here's a complete in-depth product document:

---

# **MedCompanion — AI Patient Compliance Agent**
## Complete Product & Technical Documentation

---

## **1. EXECUTIVE SUMMARY**

### **What is MedCompanion?**

MedCompanion is an AI-powered patient compliance tracking system that bridges the gap between healthcare providers and patients through automated reminders, intelligent video verification, and real-time compliance monitoring. The system combines a clinician-facing web dashboard with a patient-facing Telegram bot to monitor medication adherence and exercise completion.

### **Core Value Proposition**

- **For Doctors:** Automated patient monitoring, AI-verified compliance data, actionable alerts, reduced follow-up burden
- **For Patients:** Zero-friction interaction via Telegram, instant feedback, encouraging engagement, no app download required
- **Key Innovation:** Uses computer vision (MediaPipe) and AI (GPT-4o-mini) to automatically verify medicine-taking actions and count exercise repetitions from patient-submitted videos

### **Current Status**
- **Stage:** Proof of Concept (POC) / Working Prototype
- **Architecture:** Single-doctor hardcoded authentication (doctor-1)
- **Database:** SQLite for local development (production-ready for Firebase/PostgreSQL migration)
- **Storage:** Local file system for videos (designed for GCS/S3 migration)

---

## **2. SYSTEM ARCHITECTURE**

### **High-Level Architecture Diagram**

```
┌─────────────────────────────────────────────────────────────┐
│                     PATIENT (Telegram)                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │   Reminders  │  │ Video Upload │  │ Text Reports │      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘      │
└─────────┼──────────────────┼──────────────────┼─────────────┘
          │                  │                  │
          ▼                  ▼                  ▼
┌─────────────────────────────────────────────────────────────┐
│              TELEGRAM BOT (python-telegram-bot)              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Webhook Handler (/api/webhook/telegram)             │   │
│  │  - Command routing (/start, /help, /status)          │   │
│  │  - Video download & upload to storage                │   │
│  │  - Text message classification (side effects)        │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────┐
│            BACKEND API (FastAPI + Python 3.14)               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ REST API     │  │ AI Agent     │  │ Scheduler    │      │
│  │ Endpoints    │  │ Engine       │  │ Background   │      │
│  │              │  │              │  │ Tasks        │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Video        │  │ Database     │  │ Alert        │      │
│  │ Analysis     │  │ ORM Layer    │  │ Engine       │      │
│  │ Pipeline     │  │ (SQLAlchemy) │  │              │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
          │                  │                  │
          ▼                  ▼                  ▼
┌──────────────┐    ┌──────────────┐   ┌──────────────┐
│ GPT-4o-mini  │    │   SQLite     │   │ Local File   │
│ Vision API   │    │  Database    │   │   Storage    │
└──────────────┘    └──────────────┘   └──────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────┐
│          DOCTOR DASHBOARD (React 18 + Vite + Tailwind)       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  Dashboard   │  │   Patients   │  │  Schedules   │      │
│  │  Overview    │  │  Management  │  │   Creator    │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Compliance   │  │    Alerts    │  │     Task     │      │
│  │  Timeline    │  │   Monitor    │  │   Library    │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
```

### **Technology Stack**

#### **Backend**
- **Framework:** FastAPI 0.115.6 (async Python 3.14)
- **Database ORM:** SQLAlchemy 2.0.29 with SQLite
- **AI/ML:** 
  - OpenAI GPT-4o-mini (vision + text analysis)
  - MediaPipe Pose (exercise pose estimation)
  - OpenCV (video frame extraction)
  - SciPy (rep counting via peak detection)
- **Bot Framework:** python-telegram-bot 21.10
- **Scheduling:** In-memory asyncio background tasks (30-second intervals)
- **Configuration:** Pydantic Settings with .env support

#### **Frontend**
- **Framework:** React 18.2 with Vite 6.1
- **UI Library:** Radix UI primitives + Tailwind CSS 3.4
- **State Management:** TanStack Query 5.84 (React Query)
- **Routing:** React Router 6.26
- **Forms:** React Hook Form 7.54 + Zod validation
- **Charts:** Recharts 2.15
- **Animations:** Framer Motion 11.16

#### **External Services (POC → Production)**
| Service | POC Implementation | Production Target |
|---------|-------------------|-------------------|
| Database | SQLite (local file) | Firebase Firestore / PostgreSQL |
| File Storage | Local filesystem (`/videos`) | Google Cloud Storage (GCS) |
| Authentication | Hardcoded `doctor-1` | Firebase Auth (JWT) |
| AI Models | OpenAI GPT-4o-mini | Google Gemini 2.0 Flash |
| Scheduler | Asyncio background loop | Google Cloud Scheduler + Tasks |
| Hosting | Localhost | Google Cloud Run + Firebase Hosting |

---

## **3. CORE FEATURES**

### **3.1 Patient Management (Doctor Dashboard)**

#### **Patient Onboarding Flow**
1. **Creation:** Doctor adds patient via `/patients/new` form
   - Fields: name, age, phone, telegram_username, condition, notes
   - Auto-generates 6-character uppercase onboarding code (e.g., `A7K9M2`)
   - Initial status: `pending_onboarding`

2. **Telegram Link Generation:**
   ```
   https://t.me/MedCompanionBot?start=A7K9M2
   ```
   
3. **Patient Activation:**
   - Patient clicks link → Bot receives `/start A7K9M2`
   - Bot looks up code in database
   - Saves `telegram_chat_id` to patient record
   - Updates status to `active`
   - Sends welcome message explaining usage

#### **Patient Data Model**
```python
class Patient:
    id: str  # UUID
    doctor_id: str  # Hardcoded "doctor-1" in POC
    name: str
    age: int
    phone: str
    telegram_username: str
    telegram_chat_id: str  # Set during onboarding
    condition: str  # Medical condition being treated
    notes: str
    status: "pending_onboarding" | "active" | "paused"
    overall_compliance_score: float  # 0-100, auto-calculated
    onboarding_code: str  # 6-char unique code
    created_at: str  # ISO timestamp
    updated_at: str  # ISO timestamp
```

### **3.2 Schedule Management**

#### **Schedule Types**

**Medicine Schedule:**
- Task type: `medicine`
- Fields: task_name, dosage, times[], special_instructions
- Example: "Metformin", "500mg", ["08:00", "20:00"]

**Exercise Schedule:**
- Task type: `exercise`
- Fields: task_name, target_sets, target_reps, instruction_video_url, special_instructions
- Example: "Knee Rehab Squats", 3 sets, 10 reps, ["10:00", "18:00"]

#### **Schedule Creation Flow**
1. Doctor navigates to `/patients/:id/schedules/new`
2. Selects task type (medicine vs exercise)
3. Fills dynamic form based on type
4. Sets frequency (daily in POC), times array, date range
5. On submit: Creates schedule with `is_active=true`
6. Reminder engine immediately starts checking for due times

#### **Schedule Data Model**
```python
class Schedule:
    id: str  # UUID
    patient_id: str  # FK to patients
    task_template_id: str  # Optional FK to reusable library
    task_type: "medicine" | "exercise"
    task_name: str
    times: str[]  # ["08:00", "20:00"] in HH:MM format
    frequency: "daily"  # Extensible to weekly/monthly
    start_date: str  # ISO date
    end_date: str  # ISO date
    is_active: bool
    # Medicine-specific
    dosage: str  # e.g., "500mg"
    special_instructions: str
    # Exercise-specific
    target_sets: int
    target_reps: int
    instruction_video_url: str  # URL to demo video
    target_joints: str[]  # JSON array for pose analysis
```

### **3.3 Automated Reminder System**

#### **Reminder Engine Workflow**

**Background Process:**
- Runs every 30 seconds via asyncio task in `main.py`
- Checks all active schedules for matching current time (IST timezone)
- Prevents duplicate reminders for same schedule+time combination

**Reminder Creation Logic:**
```python
# Pseudocode from scheduler/reminder_engine.py
async def check_reminders():
    now_hhmm = current_ist_time()  # "08:00"
    today_str = current_date()  # "2024-03-29"
    
    for schedule in all_active_schedules:
        if now_hhmm in schedule.times:
            if not reminder_already_sent(schedule.id, today_str):
                reminder = create_reminder({
                    "schedule_id": schedule.id,
                    "patient_id": schedule.patient_id,
                    "scheduled_for": f"{today_str}T{now_hhmm}:00Z",
                    "status": "pending"
                })
                await send_telegram_message(patient.chat_id, reminder)
                update_reminder_status("sent")
```

#### **Message Templates**

**Medicine Reminder:**
```markdown
⏰ **Time to take your medicine!**

💊 **Medicine:** {task_name}
📝 **Dosage:** {dosage}
📋 **Instructions:** {special_instructions}

Please record a short video showing yourself taking the medicine.
Reply to this message with the video! 📹
```

**Exercise Reminder:**
```markdown
⏰ **Time for your exercise!**

💪 **Exercise:** {task_name}
🎯 **Target:** {target_sets} sets × {target_reps} reps
📋 **Instructions:** {special_instructions}

Perform your exercise and record a video as proof.
Send the video as a reply to this message! 📹
```

### **3.4 Video Analysis Pipeline**

#### **Medicine Video Analysis**

**Pipeline Steps:**
1. **Frame Extraction:** Extract 5 evenly-spaced frames from video using OpenCV
2. **Base64 Encoding:** Convert frames to base64 strings
3. **GPT-4o-mini Vision Call:** Send frames with structured prompt
4. **JSON Parsing:** Extract analysis results
5. **Compliance Record Creation:** Store in database

**Vision Prompt Strategy:**
```python
MEDICINE_VISION_PROMPT = """
Analyze these video frames of a patient who was scheduled to take their medicine.

YOUR TASK: Determine if the patient PERFORMED A MEDICINE-TAKING ACTION.
You are checking BEHAVIOR only — do NOT try to identify specific medications.

MARK AS "completed" IF YOU SEE ANY OF THESE:
- Patient putting something in their mouth (pill, tablet, capsule)
- Patient drinking from a bottle, cup, or glass (likely taking liquid medicine)
- Patient using an inhaler, nasal spray, or nebulizer
- Patient applying cream, drops, or topical medication
- Patient swallowing with water
- Patient holding medicine packaging and consuming something
- ANY action that reasonably looks like taking medicine

MARK AS "not_completed" ONLY IF:
- Video clearly shows NO medicine-taking action whatsoever
- Patient is doing something completely unrelated

WHEN IN DOUBT -> "completed" with confidence "low"
Give them the benefit of the doubt.

RESPOND WITH ONLY THIS JSON:
{
  "status": "completed" or "not_completed",
  "action_observed": "brief description",
  "medicine_form": "pill" | "liquid" | "inhaler" | "topical" | "unknown",
  "confidence": "high" | "medium" | "low",
  "notes_for_doctor": "detailed observations"
}
"""
```

**Analysis Output Example:**
```json
{
  "status": "completed",
  "action_observed": "Patient holding white pill and drinking water from glass",
  "medicine_form": "pill",
  "confidence": "high",
  "notes_for_doctor": "Clear view of patient bringing hand to mouth with visible pill. Swallowed with water. Good lighting and camera angle."
}
```

#### **Exercise Video Analysis**

**Multi-Stage Pipeline:**

**Stage 1: Pose Estimation (Free, Local CPU)**
```python
from analysis.pose_estimator import extract_pose_data

pose_data = extract_pose_data(video_path)
# Returns:
{
  "person_detected": bool,
  "total_frames_processed": int,
  "landmarks": [frame_landmarks],  # 33 MediaPipe landmarks per frame
  "joint_angles": {
    "left_knee": [angle_per_frame],
    "right_knee": [angle_per_frame],
    "left_hip": [angle_per_frame],
    # ... more joints
  }
}
```

**Stage 2: Rep Counting (Free, Mathematical)**
```python
from analysis.rep_counter import analyze_exercise

result = analyze_exercise(pose_data, "squat", target_reps=10)
# Uses scipy.signal.find_peaks() on primary joint angle time-series
# For squats: analyzes knee angle peaks (extension = standing up)

# Returns:
{
  "compliant": bool,
  "reps_completed": int,
  "target_reps": int,
  "completion_percentage": float,
  "good_form_reps": int,  # Reps meeting ROM thresholds
  "form_issues": ["knee_valgus", "insufficient_depth"],
  "symmetry_score": float,
  "duration_seconds": float
}
```

**Stage 3: GPT-4o-mini Text Report (Cheap, ~100 tokens)**
```python
from analysis.exercise import _generate_report

report = await _generate_report(exercise_result)
# Sends JSON data to GPT, asks for 3-4 sentence physiotherapist report
# No images sent - text only for cost efficiency
```

**Final Output Example:**
```json
{
  "status": "completed",
  "exercise_type": "squat",
  "reps_completed": 8,
  "target_reps": 10,
  "completion_percentage": 80,
  "form_quality": "fair",
  "good_form_reps": 6,
  "form_issues": [
    "Knees caved inward on reps 5-7",
    "Did not reach parallel depth on final 2 reps"
  ],
  "symmetry_score": 0.85,
  "duration_seconds": 45.2,
  "confidence": "high",
  "notes_for_doctor": "Patient completed 8/10 target reps with generally good effort. Form degradation observed in later reps: knees showed valgus collapse and depth decreased. Recommend cueing 'knees out' and controlled tempo. Overall compliance acceptable but room for improvement.",
  "raw_data": { /* full MediaPipe analysis */ }
}
```

### **3.5 Compliance Scoring & Alerts**

#### **Compliance Status Values**

| Status | Meaning | Trigger Conditions |
|--------|---------|-------------------|
| `completed` | On-time successful completion | Video received ≤30 min after reminder, AI confirms action |
| `completed_late` | Late but valid completion | Video received 30-180 min after reminder |
| `partial` | Incomplete performance | Exercise reps < 80% of target, or medicine form uncertainty |
| `missed` | No response | No video received after 3 hours + 2 follow-ups |
| `unclear` | Video quality issue | AI cannot determine action, requests re-submission |
| `invalid` | Wrong activity | Video shows completely unrelated content |

#### **Patient Overall Score Calculation**

```python
# Simplified scoring algorithm (from services/compliance_scorer.py)
async def update_patient_score(patient_id: str):
    records = get_recent_records(patient_id, days=30)
    
    total_points = 0
    max_points = len(records) * 100
    
    for record in records:
        if record.status == "completed":
            total_points += 100
        elif record.status == "completed_late":
            total_points += 80
        elif record.status == "partial":
            # Proportional to completion
            completion = record.ai_analysis.get("completion_percentage", 50)
            total_points += completion
        elif record.status == "unclear":
            total_points += 50  # Partial credit for attempting
        # missed/invalid = 0 points
    
    new_score = (total_points / max_points) * 100
    update_patient_overall_score(patient_id, new_score)
```

#### **Alert Engine**

**Alert Types:**
1. **missed_task:** Patient failed to respond within 3 hours
2. **low_compliance:** Overall score dropped below 50%
3. **side_effect:** Patient reported symptoms via text message

**Severity Levels:**
- **High:** 3+ consecutive missed tasks, compliance <30%, severe side effects
- **Medium:** 2 consecutive missed tasks, compliance 30-50%, moderate side effects
- **Low:** 1 missed task, compliance 50-70%, mild side effects

**Alert Creation Example:**
```python
from services.alert_engine import create_side_effect_alert

create_side_effect_alert(
    db=db,
    patient_id="patient-123",
    doctor_id="doctor-1",
    description="Patient reported dizziness and nausea after morning dose"
)
```

---

## **4. API ENDPOINT REFERENCE**

### **Authentication (POC Limitation)**
> ⚠️ **Note:** Current implementation uses hardcoded `doctor-1` for all requests. Production requires Firebase Auth JWT middleware.

### **Patients API**

#### `GET /api/patients`
List all patients for current doctor.

**Response:**
```json
[
  {
    "id": "patient-123",
    "name": "John Doe",
    "age": 65,
    "condition": "Type 2 Diabetes",
    "status": "active",
    "overall_compliance_score": 78.5,
    "telegram_chat_id": "123456789",
    "created_at": "2024-03-15T10:30:00Z"
  }
]
```

#### `POST /api/patients`
Create new patient.

**Request Body:**
```json
{
  "name": "Jane Smith",
  "age": 72,
  "phone": "+91 98765 43210",
  "telegram_username": "@janesmith",
  "condition": "Post-Knee Replacement Surgery",
  "notes": "Requires daily physiotherapy exercises"
}
```

**Response:**
```json
{
  "id": "patient-456",
  "name": "Jane Smith",
  "onboarding_code": "K7M9P2",
  "status": "pending_onboarding",
  "created_at": "2024-03-29T08:15:00Z"
}
```

#### `GET /api/patients/{id}`
Get single patient details.

#### `PUT /api/patients/{id}`
Update patient information.

#### `DELETE /api/patients/{id}`
Delete patient and cascade all related records.

### **Schedules API**

#### `GET /api/patients/{id}/schedules`
List active schedules for patient.

**Response:**
```json
[
  {
    "id": "schedule-789",
    "task_type": "medicine",
    "task_name": "Metformin",
    "dosage": "500mg",
    "times": ["08:00", "20:00"],
    "frequency": "daily",
    "start_date": "2024-03-01",
    "end_date": "2024-06-01",
    "is_active": true,
    "special_instructions": "Take with food to avoid stomach upset"
  },
  {
    "id": "schedule-790",
    "task_type": "exercise",
    "task_name": "Knee Flexion Stretch",
    "target_sets": 3,
    "target_reps": 10,
    "times": ["10:00", "18:00"],
    "special_instructions": "Hold each stretch for 5 seconds"
  }
]
```

#### `POST /api/patients/{id}/schedules`
Create new schedule.

**Request Body (Medicine):**
```json
{
  "task_type": "medicine",
  "task_name": "Lisinopril",
  "dosage": "10mg",
  "times": ["09:00"],
  "frequency": "daily",
  "start_date": "2024-03-29",
  "end_date": "2024-12-31",
  "special_instructions": "Monitor blood pressure regularly"
}
```

**Request Body (Exercise):**
```json
{
  "task_type": "exercise",
  "task_name": "Wall Squats",
  "target_sets": 3,
  "target_reps": 12,
  "times": ["11:00", "17:00"],
  "frequency": "daily",
  "start_date": "2024-03-29",
  "end_date": "2024-05-29",
  "special_instructions": "Keep back flat against wall, descend slowly"
}
```

#### `DELETE /api/schedules/{id}`
Soft-delete schedule (sets `is_active=false`).

### **Compliance API**

#### `GET /api/patients/{id}/compliance`
Get compliance history for patient.

**Response:**
```json
{
  "patient": { /* patient object */ },
  "records": [
    {
      "id": "record-123",
      "task_type": "exercise",
      "task_name": "Wall Squats",
      "scheduled_time": "2024-03-29T11:00:00Z",
      "completed_at": "2024-03-29T11:15:00Z",
      "status": "completed",
      "delay_minutes": 15,
      "video_url": "/videos/patient-456/video123.mp4",
      "ai_analysis": {
        "reps_completed": 10,
        "target_reps": 12,
        "form_quality": "good",
        "completion_percentage": 83.3
      },
      "analysis_details": "{\"form_quality\":\"good\",\"reps_completed\":10}",
      "is_compliant": true,
      "doctor_notes": "",
      "doctor_override": false,
      "timestamp": "2024-03-29T11:15:00Z"
    }
  ]
}
```

#### `GET /api/compliance/{id}/video-url`
Get signed URL for compliance video (60-minute expiry).

**Response:**
```json
{
  "signed_url": "https://storage.googleapis.com/bucket/videos/patient-456/video123.mp4?X-Goog-Algorithm=..."
}
```

#### `PUT /api/compliance/{id}/override`
Doctor manually overrides AI decision.

**Request Body:**
```json
{
  "status": "completed"  // Override to mark as compliant despite AI flagging
}
```

#### `PUT /api/compliance/{id}/notes`
Add clinical notes to compliance record.

**Request Body:**
```json
{
  "doctor_notes": "Patient struggling with depth. Will adjust targets in next review."
}
```

### **Dashboard API**

#### `GET /api/dashboard/overview`
Get aggregated stats for dashboard home page.

**Response:**
```json
{
  "total_patients": 12,
  "active_patients": 10,
  "tasks_today": 45,
  "completed_today": 32,
  "missed_today": 5,
  "pending_alerts": 3,
  "average_compliance": 76.4
}
```

### **Alerts API**

#### `GET /api/alerts`
List alerts sorted by severity/date.

**Response:**
```json
[
  {
    "id": "alert-789",
    "patient_id": "patient-123",
    "patient_name": "John Doe",
    "type": "missed_task",
    "severity": "medium",
    "title": "Missed Morning Medication",
    "message": "Patient did not respond to 08:00 Metformin reminder after 2 follow-ups",
    "is_read": false,
    "created_at": "2024-03-29T11:30:00Z"
  }
]
```

#### `PUT /api/alerts/{id}/read`
Mark alert as read.

### **Agent API**

#### `POST /api/agent/analyze-prescription`
Upload prescription image for AI-powered schedule creation.

**Request:** Multipart form with image file

**Response:**
```json
{
  "medicines": [
    {
      "name": "Metformin HCl",
      "strength": "500mg",
      "frequency": "twice daily",
      "instructions": "Take with meals"
    }
  ],
  "suggested_schedules": [
    {
      "task_name": "Metformin",
      "dosage": "500mg",
      "times": ["08:00", "20:00"],
      "special_instructions": "Take with meals to reduce GI upset"
    }
  ]
}
```

#### `POST /api/agent/chat`
Chat with AI assistant about patient compliance patterns.

**Request:**
```json
{
  "query": "Which patients have compliance below 60% this week?"
}
```

**Response:**
```json
{
  "response": "This week, 3 patients have compliance below 60%:\n\n1. **John Doe** (45%) - Missing evening doses consistently\n2. **Jane Smith** (52%) - Struggling with morning exercises\n3. **Robert Wilson** (58%) - Multiple late submissions\n\nWould you like me to generate intervention recommendations?",
  "sources": ["compliance_records", "patient_profiles"]
}
```

### **Task Management API**

#### `GET /api/tasks/templates`
List doctor's reusable task templates.

#### `POST /api/tasks/templates`
Create new exercise/medicine template.

#### `DELETE /api/tasks/templates/{id}`
Delete template.

### **Internal Scheduler Endpoints**

#### `POST /api/internal/check-reminders`
Manually trigger reminder check (used by Cloud Scheduler in production).

#### `POST /api/internal/send-followup`
Trigger follow-up for overdue reminder (used by Cloud Tasks).

**Request:**
```json
{
  "reminder_id": "reminder-123",
  "action": "followup"  // or "mark_missed"
}
```

### **Webhook Endpoint**

#### `POST /api/webhook/telegram`
Telegram webhook receiver.

**Payload (from Telegram):**
```json
{
  "update_id": 123456789,
  "message": {
    "message_id": 987,
    "chat": {"id": "123456789"},
    "video": {"file_id": "BAACAgUAAx...", "file_size": 1234567},
    "caption": "Morning exercise done!"
  }
}
```

---

## **5. DATABASE SCHEMA (SQLAlchemy)**

### **Entity Relationship Diagram**

```
┌─────────────────┐         ┌─────────────────┐
│    Patient      │◄────────│     Alert       │
├─────────────────┤         ├─────────────────┤
│ id (PK)         │         │ id (PK)         │
│ doctor_id       │         │ doctor_id (FK)  │
│ name            │         │ patient_id (FK) │
│ condition       │         │ type            │
│ status          │         │ severity        │
│ chat_id         │         │ title           │
│ score           │         │ message         │
└────┬────────────┘         │ is_read         │
     │                      └─────────────────┘
     │
     │ 1:N
     ▼
┌─────────────────┐         ┌─────────────────┐
│    Schedule     │◄────────│    Reminder     │
├─────────────────┤         ├─────────────────┤
│ id (PK)         │         │ id (PK)         │
│ patient_id (FK) │         │ schedule_id (FK)│
│ task_type       │         │ patient_id (FK) │
│ task_name       │         │ status          │
│ times (JSON)    │         │ scheduled_for   │
│ dosage          │         │ sent_at         │
│ target_reps     │         │ followup_count  │
│ is_active       │         │ video_gcs_url   │
└────┬────────────┘         └────┬────────────┘
     │                           │
     │ 1:N                       │ 1:1
     ▼                           ▼
┌─────────────────┐         ┌──────────────────┐
│  TaskTemplate   │         │ ComplianceRecord │
├─────────────────┤         ├──────────────────┤
│ id (PK)         │         │ id (PK)          │
│ doctor_id       │         │ reminder_id (FK) │
│ task_type       │         │ schedule_id (FK) │
│ name            │         │ patient_id (FK)  │
│ description     │         │ status           │
│ video_filename  │         │ ai_analysis(JSON)│
│ default_reps    │         │ video_url        │
└─────────────────┘         │ delay_minutes    │
                            │ is_compliant     │
                            │ doctor_notes     │
                            └──────────────────┘
```

### **Full Table Definitions**

See [`backend/db/models.py`](backend/db/models.py) for complete SQLAlchemy model definitions.

---

## **6. FRONTEND PAGES & COMPONENTS**

### **Page Structure**

```
frontend/src/
├── App.jsx                 # Root router + query client
├── pages/
│   ├── Dashboard.jsx       # Overview stats + patient cards
│   ├── Patients.jsx        # Patient list table
│   ├── NewPatient.jsx      # Add patient form
│   ├── PatientDetail.jsx   # Patient profile + schedules + compliance
│   ├── NewSchedule.jsx     # Create/edit schedule form
│   ├── Alerts.jsx          # Alert inbox
│   ├── Tasks.jsx           # Task template library
│   └── Settings.jsx        # Doctor profile + preferences
├── components/
│   ├── layout/
│   │   └── AppLayout.jsx   # Nav sidebar + main content area
│   ├── ui/                 # shadcn/ui primitives (49 components)
│   └── dashboard/
│       ├── PatientCard.jsx # Reusable patient summary card
│       ├── ScoreBadge.jsx  # Compliance score indicator
│       └── AlertBadge.jsx  # Unread alert counter
└── api/
    ├── patients.js         # Axios wrappers for patient endpoints
    ├── schedules.js        # Schedule API calls
    ├── compliance.js       # Compliance record fetching
    ├── alerts.js           # Alert management
    └── client.js           # Base axios instance config
```

### **Key Page Workflows**

#### **Dashboard Overview (`/dashboard`)**

**Components:**
- Stats cards: Active patients, tasks today, completed, missed
- Patient cards sorted by compliance score (lowest first)
- Recent alerts panel (top 4 unread)

**Data Fetching:**
```javascript
const { data: patients = [] } = useQuery({
  queryKey: ["patients"],
  queryFn: getPatients,
});

const { data: alerts = [] } = useQuery({
  queryKey: ["alerts"],
  queryFn: getAlerts,
});
```

**Visual Features:**
- Color-coded scores: Green (≥80%), Yellow (50-80%), Red (<50%)
- Trend arrows showing week-over-week change
- Progress bars for quick visual scanning

#### **Patient Detail (`/patients/:id`)**

**Tabs/Sections:**
1. **Profile Header:** Name, age, condition, contact info, overall score
2. **Active Schedules List:** Table of current medicines + exercises
3. **Compliance Calendar:** Heatmap grid of past 30 days
4. **Today's Tasks:** Checklist with status badges
5. **Video Review Modal:** Click any task → watch video + see AI analysis + add notes

**Key Component:** `ComplianceTimeline.jsx`
- Vertical timeline of compliance records
- Each item shows: time, task name, status badge, delay indicator
- Click to expand: video player, AI analysis JSON, doctor notes field

#### **New Schedule (`/patients/:id/schedules/new`)**

**Form Logic:**
- Task type selector toggles between medicine/exercise fields
- Dynamic time picker: Add/remove time slots array
- Date range pickers with validation (end ≥ start)
- Exercise-specific: Target sets/reps inputs, instruction video upload
- Medicine-specific: Dosage text field, administration instructions

**Validation (Zod Schema):**
```javascript
const scheduleSchema = z.object({
  task_type: z.enum(["medicine", "exercise"]),
  task_name: z.string().min(1, "Required"),
  times: z.array(z.string().regex(/^\d{2}:\d{2}$/)),
  frequency: z.enum(["daily", "weekly"]),
  start_date: z.string(),
  end_date: z.string(),
}).refine(data => data.end_date >= data.start_date, {
  message: "End date must be after start date"
});
```

---

## **7. AI AGENT ARCHITECTURE**

### **Two Agent Implementations**

The codebase contains **two distinct agent implementations**:

#### **1. OpenAI-Based Agent (`agent/root_agent.py`)**
- **Purpose:** General-purpose conversational agent for text queries
- **Model:** GPT-4o-mini
- **Tools:** 8 function-calling tools (get_pending_reminder, save_compliance_record, etc.)
- **Use Case:** Patient text messages, side effect logging, schedule queries

**Agent Loop:**
```python
async def run_agent(user_message: str, session_id: str = None) -> str:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message}
    ]
    
    while True:
        response = await openai.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            tools=TOOL_SCHEMAS,
            tool_choice="auto"
        )
        
        msg = response.choices[0].message
        messages.append(msg)
        
        if not msg.tool_calls:
            break  # Agent finished
        
        # Execute tools and append results
        for tool_call in msg.tool_calls:
            result = await execute_tool(tool_call)
            messages.append({"role": "tool", "content": result})
    
    return msg.content
```

#### **2. Deterministic Video Pipeline (`agent/video_pipeline.py`)**
- **Purpose:** Optimized, cost-efficient video analysis
- **Philosophy:** Minimize API calls by using local computation (MediaPipe) and templates
- **API Calls:** Exactly 1 per video (GPT-4o-mini vision or text)

**Why Two Pipelines?**
- **Root Agent:** Flexible, conversational, handles unpredictable text inputs
- **Video Pipeline:** Highly optimized, repeatable process where every step is predetermined
- **Cost Savings:** Video pipeline avoids unnecessary agent loop iterations

### **Tool Catalog**

#### **Tool 1: `get_pending_reminder(patient_id)`**
Finds most recent unresponded reminder for context.

#### **Tool 2: `analyze_medicine_video(video_path)`**
Extracts frames, calls GPT vision, returns structured analysis.

#### **Tool 3: `analyze_exercise_video(video_path, exercise_name, target_reps)`**
Runs MediaPipe + rep counting + GPT text report.

#### **Tool 4: `save_compliance_record(...)`**
Writes compliance record to database, updates reminder status.

#### **Tool 5: `send_telegram_message(chat_id, message)`**
Sends text response to patient.

#### **Tool 6: `get_next_task(patient_id)`**
Queries schedules to find next upcoming task.

#### **Tool 7: `get_patient_schedule(patient_id)`**
Returns full active schedule list.

#### **Tool 8: `log_side_effect(patient_id, description, doctor_id)`**
Creates high-priority alert in database.

---

## **8. VIDEO ANALYSIS DEEP DIVE**

### **MediaPipe Pose Estimation**

**33 Body Landmarks Detected:**
```
Head: [0-10] - Nose, eyes, ears, mouth
Torso: [11-12, 23-24] - Shoulders, hips
Arms: [13-22] - Elbows, wrists, hands
Legs: [25-32] - Knees, ankles, feet
```

**Joint Angle Calculations:**
```python
def calculate_angle(a, b, c):
    """Calculate angle at point b given three landmark coordinates."""
    a = np.array([a.x, a.y])
    b = np.array([b.x, b.y])
    c = np.array([c.x, c.y])
    
    radians = np.arctan2(c[1]-b[1], c[0]-b[0]) - np.arctan2(a[1]-b[1], a[0]-b[0])
    angle = np.abs(radians * 180.0 / np.pi)
    
    if angle > 180.0:
        angle = 360 - angle
    
    return angle
```

**Exercise-Specific Primary Angles:**
- **Squat:** Knee angle (hip-knee-ankle) - Extension indicates standing up
- **Bicep Curl:** Elbow angle (shoulder-elbow-wrist) - Flexion indicates curl
- **Shoulder Press:** Elbow angle - Extension indicates pressing overhead
- **Lunge:** Hip angle + knee angle - Combined for depth measurement

### **Rep Counting Algorithm**

```python
from scipy.signal import find_peaks

def count_reps(angle_time_series, exercise_type):
    """
    Find peaks in joint angle data to count repetitions.
    For squats: peak = full extension (standing)
    """
    # Normalize angles
    angles = np.array(angle_time_series)
    
    # Invert for squats (we want peaks at extension)
    if exercise_type == "squat":
        angles = 180 - angles  # Flip so standing = peak
    
    # Find peaks with prominence filtering
    peaks, properties = find_peaks(
        angles,
        prominence=15,  # Minimum peak height variation
        distance=20     # Minimum frames between peaks (prevents double-counting)
    )
    
    return len(peaks)
```

### **Form Quality Metrics**

**Range of Motion (ROM) Thresholds:**
```python
EXERCISE_PROFILES = {
    "squat": {
        "primary_joint": "knee",
        "rom_threshold": {
            "min_angle": 70,   # Parallel squat = ~90° knee flexion
            "max_angle": 170   # Full extension = ~180°
        },
        "form_issues": {
            "knee_valgus": "Knee moves inward during ascent",
            "heel_lift": "Heel rises off ground (ankle mobility)",
            "forward_lean": "Excessive torso lean (>45°)"
        }
    },
    "bicep_curl": {
        "primary_joint": "elbow",
        "rom_threshold": {
            "min_angle": 40,   # Full contraction
            "max_angle": 160   # Full extension
        }
    }
}
```

**Symmetry Scoring:**
```python
def calculate_symmetry(left_angles, right_angles):
    """Compare left vs right limb movement patterns."""
    correlation = np.corrcoef(left_angles, right_angles)[0, 1]
    return abs(correlation)  # 1.0 = perfect symmetry, 0.0 = no correlation
```

---

## **9. SECURITY & PRODUCTION CONSIDERATIONS**

### **Current POC Limitations**

#### **Critical (Must Fix Before Production)**

1. **Authentication:**
   - ❌ Current: Hardcoded `DOC_ID = "doctor-1"` in every API endpoint
   - ✅ Required: Firebase Auth JWT middleware extracting `doctor_id` from token
   - **Migration Path:**
     ```python
     # Replace this in every endpoint:
     DOC_ID = "doctor-1"
     
     # With this:
     from fastapi import Depends
     from services.auth import get_current_user
     
     async def create_patient(
         body: PatientCreate,
         db: Session = Depends(get_db),
         current_user = Depends(get_current_user)  # Firebase JWT verified
     ):
         data["doctor_id"] = current_user.uid  # From decoded token
     ```

2. **Database Concurrency:**
   - ❌ Current: SQLite with `check_same_thread=False`
   - ✅ Required: PostgreSQL or Firebase Firestore
   - **Why:** SQLite locks entire database on write, will fail under concurrent load

3. **Multi-Tenancy Isolation:**
   - ❌ Current: All doctors share same tables with `doctor_id` filter
   - ✅ Required: Row Level Security (RLS) policies or separate schemas
   - **Risk:** SQL bug could expose Patient A to Doctor B

#### **Medium Priority**

4. **File Storage:**
   - ❌ Current: Local filesystem (`/videos/patient-id/file.mp4`)
   - ✅ Required: Google Cloud Storage with signed URLs
   - **Code Already Exists:** See `services/storage.py` - just needs enabling

5. **Rate Limiting:**
   - ❌ Current: No limits on `/api/agent/*` endpoints
   - ✅ Required: slowapi or custom rate limiter (10 req/min per doctor)
   - **Risk:** Malicious actor could drain API quota

6. **CORS Configuration:**
   - ❌ Current: Allows `localhost:5173` and `localhost:3000` only (safe for dev)
   - ✅ Required: Restrict to production domain (e.g., `app.medcompanion.com`)

7. **Secret Management:**
   - ❌ Current: `.env` files in project directory
   - ✅ Required: Google Secret Manager or AWS Secrets Manager

### **Production Migration Checklist**

```markdown
## Phase 1: Security Foundation
- [ ] Implement Firebase Auth middleware
- [ ] Add JWT verification decorator for all routes
- [ ] Migrate SQLite → PostgreSQL (use Alembic for migrations)
- [ ] Enable HTTPS on all endpoints

## Phase 2: Scalability
- [ ] Move videos to GCS
- [ ] Deploy backend to Google Cloud Run
- [ ] Set up Cloud Scheduler for reminders (replace asyncio loop)
- [ ] Configure Cloud Tasks for follow-ups

## Phase 3: Monitoring
- [ ] Add structured logging (Google Cloud Logging)
- [ ] Implement API usage metrics dashboard
- [ ] Set up error alerting (Sentry or similar)
- [ ] Create admin dashboard for system health

## Phase 4: Compliance
- [ ] HIPAA audit (if handling US patients)
- [ ] GDPR compliance (EU patients)
- [ ] Data retention policies (auto-delete old videos)
- [ ] Audit trail for all data access
```

---

## **10. DEPLOYMENT GUIDE**

### **Local Development Setup**

#### **Prerequisites**
- Python 3.14+
- Node.js 18+
- Telegram Bot Token (from @BotFather)
- OpenAI API Key

#### **Backend Setup**
```bash
cd medcompanion/backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Mac/Linux

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp ../.env.example ../.env

# Edit .env with your keys:
# TELEGRAM_BOT_TOKEN=your_token_here
# OPENAI_API_KEY=sk-...

# Run database migrations (if any)
python scripts/migrate_and_seed.py

# Start server
uvicorn main:app --reload --port 8000
```

#### **Frontend Setup**
```bash
cd medcompanion/frontend

# Install dependencies
npm install

# Copy environment template
cp .env.example .env.local

# Edit with backend URL:
# VITE_API_URL=http://localhost:8000

# Start dev server
npm run dev
```

#### **Telegram Webhook Configuration**
```bash
# Use ngrok for local testing
ngrok http 8000

# Copy the https URL (e.g., https://abc123.ngrok.io)
# Set Telegram webhook:
curl -X POST "https://api.telegram.org/bot<YOUR_TOKEN>/setWebhook?url=https://abc123.ngrok.io/api/webhook/telegram"
```

### **Production Deployment (Google Cloud)**

#### **Backend (Cloud Run)**

**Dockerfile:**
```dockerfile
FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8080

CMD exec uvicorn main:app --host 0.0.0.0 --port 8080 --workers 4
```

**Deploy Commands:**
```bash
# Build container
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/medcompanion-backend

# Deploy to Cloud Run
gcloud run deploy medcompanion-backend \
  --image gcr.io/YOUR_PROJECT_ID/medcompanion-backend \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars GOOGLE_AI_API_KEY=$GOOGLE_AI_API_KEY \
  --set-env-vars TELEGRAM_BOT_TOKEN=$TELEGRAM_BOT_TOKEN \
  --set-env-vars DATABASE_URL=postgresql://user:pass@host:5432/medcompanion
```

#### **Frontend (Firebase Hosting)**

**Build & Deploy:**
```bash
cd frontend

# Build production bundle
npm run build

# Deploy to Firebase
firebase deploy --only hosting
```

#### **Database Migration**

**From SQLite to PostgreSQL:**
```python
# Alembic migration script
def upgrade():
    op.create_table('patients',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('doctor_id', sa.String(), nullable=False),
        # ... all other columns
        sa.PrimaryKeyConstraint('id')
    )
    # Repeat for all tables
```

---

## **11. TESTING STRATEGY**

### **Test Categories**

#### **Unit Tests** (`tests/test_*.py`)
- Test individual functions in isolation
- Mock external APIs (OpenAI, Telegram)
- Example: Test rep counting algorithm with synthetic angle data

```python
def test_squat_rep_counter():
    # Simulated knee angle time-series (standing = 170°, squat = 80°)
    angles = [170, 150, 120, 90, 85, 90, 120, 150, 170] * 5  # 5 reps
    
    result = count_reps(angles, "squat")
    assert result == 5
```

#### **Integration Tests**
- Test API endpoints with test database
- Verify full request/response cycle
- Example: Create patient → create schedule → trigger reminder → verify DB state

```python
def test_create_patient_endpoint(client, test_db):
    response = client.post("/api/patients", json={
        "name": "Test Patient",
        "age": 50,
        "condition": "Hypertension"
    })
    
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Test Patient"
    assert "onboarding_code" in data
    assert len(data["onboarding_code"]) == 6
```

#### **End-to-End Tests**
- Simulate real user workflows
- Use Playwright for frontend testing
- Example: Doctor logs in → adds patient → creates schedule → patient receives reminder → sends video → doctor sees result

### **Test Coverage Goals**
- **Critical Paths:** 90%+ (video analysis, compliance scoring)
- **API Endpoints:** 80%+ (all CRUD operations)
- **Frontend Components:** 70%+ (user interactions)

---

## **12. PERFORMANCE OPTIMIZATION**

### **Current Bottlenecks**

1. **Video Upload Size:**
   - Issue: Patients may send 50MB+ videos
   - Impact: Slow webhook processing, memory spikes
   - **Fix:** Compress videos before analysis (ffmpeg `-vf scale=-1:720`)

2. **GPT Vision Latency:**
   - Issue: 5-frame analysis takes 3-5 seconds
   - Impact: Patient waits for response
   - **Fix:** Async processing - acknowledge receipt immediately, send analysis later

3. **Database Queries:**
   - Issue: N+1 queries when listing patients with schedules
   - Impact: Dashboard loads slowly with many patients
   - **Fix:** Eager loading with SQLAlchemy relationships

### **Optimization Roadmap**

```python
# BEFORE: N+1 query problem
patients = db.query(Patient).all()
for patient in patients:
    schedules = patient.schedules  # Triggers query per patient!

# AFTER: Eager loading
patients = db.query(Patient).options(
    joinedload(Patient.schedules)
).all()
# Single query with JOIN
```

---

## **13. FEATURE ROADMAP**

### **Phase 1: Core Enhancements (Q2 2026)**
- [ ] **Multi-Doctor Support:** Proper authentication and data isolation
- [ ] **Exercise Library:** Pre-built templates for common physiotherapy exercises
- [ ] **Protocol Builder:** Bundle multiple exercises into standardized protocols (e.g., "Post-Knee Replacement 6-Week Program")
- [ ] **Carer Mode:** Secondary Telegram contact for family member summaries

### **Phase 2: Advanced AI (Q3 2026)**
- [ ] **Prescription Scanner:** OCR + NLP to auto-create schedules from prescription photos
- [ ] **Predictive Analytics:** Identify patients at risk of dropping out based on compliance trends
- [ ] **Natural Language Insights:** "Show me all patients who missed >3 doses this week"
- [ ] **Form Correction AI:** Real-time feedback during exercise (not just post-analysis)

### **Phase 3: Platform Expansion (Q4 2026)**
- [ ] **WhatsApp Integration:** Alternative to Telegram for broader adoption
- [ ] **SMS Fallback:** For patients without smartphones
- [ ] **Wearable Integration:** Apple Watch / Fitbit step counting for activity verification
- [ ] **Telehealth Module:** In-app video consultations for follow-ups

### **Phase 4: Enterprise Features (2027)**
- [ ] **Hospital EMR Integration:** HL7/FHIR compatibility for Epic/Cerner
- [ ] **Clinical Trial Module:** Enhanced audit trails for FDA compliance
- [ ] **Population Health Dashboard:** Aggregate analytics for healthcare systems
- [ ] **Insurance Reporting:** Automated compliance reports for reimbursement

---

## **14. KNOWN ISSUES & LIMITATIONS**

### **POC Limitations**
1. **Single Doctor:** All data belongs to `doctor-1`
2. **No User Management:** Cannot add multiple doctors or staff
3. **Manual Timezone:** Hardcoded to IST (UTC+5:30)
4. **No Bulk Import:** Must add patients one-by-one
5. **Limited Exercise Types:** Only supports exercises with defined MediaPipe profiles

### **Technical Debt**
1. **Hardcoded Constants:** `DOC_ID`, timezone offsets, API model names
2. **Missing Error Handling:** Some endpoints crash on malformed input
3. **Inconsistent Naming:** Mix of snake_case and camelCase in API responses
4. **No API Versioning:** All endpoints are `/api/*` without version prefix

---

## **15. APPENDIX**

### **A. Environment Variables Reference**

#### **Backend (.env)**
```bash
# Required
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxx

# Optional (with defaults)
DATABASE_URL=sqlite:///./medcompanion.db
BACKEND_URL=http://localhost:8000
FRONTEND_URL=http://localhost:5173
TIMEZONE=Asia/Kolkata

# Production Only
GCP_PROJECT_ID=your-project
GCS_VIDEO_BUCKET=medcompanion-videos
GOOGLE_AI_API_KEY=xxxxxxxxxx
```

#### **Frontend (.env.local)**
```bash
VITE_API_URL=http://localhost:8000
VITE_FIREBASE_API_KEY=xxxxxxxxxx
VITE_FIREBASE_AUTH_DOMAIN=medcompanion.firebaseapp.com
```

### **B. Common Workflows**

#### **Reset Test Data**
```bash
cd backend
python scripts/reset_test_data.py
# Wipes database and seeds fresh test patients + schedules
```

#### **Run Tests**
```bash
cd backend
pytest tests/ -v --cov=backend
```

#### **Build Frontend for Production**
```bash
cd frontend
npm run build
# Outputs to dist/ folder
```

###