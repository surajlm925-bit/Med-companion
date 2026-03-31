
# PROJECT: MedCompanion — AI Patient Compliance Agent
# TYPE: Proof of Concept (POC)
# GOAL: Working end-to-end demo in the shortest time possible

## WHAT THIS PRODUCT DOES (Read This First)

A doctor uploads a patient's medicine/exercise schedule on a web dashboard.
An AI agent sends reminders to the patient on Telegram at scheduled times.
The reminder includes the medicine name or an exercise instruction video.
The patient records a short video of themselves completing the task.
The patient sends the video back on Telegram.
The AI analyzes the video to check if the task was done.
The doctor sees the results (done/missed/late/partial) on the dashboard.

## TECH STACK (Use exactly these)

- Backend: Python 3.14.2, FastAPI, Google ADK (Agent Development Kit)
- Database: Firebase Firestore
- File Storage: Google Cloud Storage (GCS)
- Auth: Firebase Auth (email/password for doctors)
- Frontend: Next.js 14, TypeScript, Tailwind CSS, shadcn/ui
- Telegram Bot: python-telegram-bot v20+
- AI: Google Gemini 1.5 Pro (via ADK), MediaPipe Pose
- Scheduler: Google Cloud Scheduler + Cloud Tasks
- Hosting: Google Cloud Run (backend), Firebase Hosting (frontend)

## PROJECT STRUCTURE

```
medcompanion/
├── backend/
│   ├── main.py                    # FastAPI app entry point
│   ├── config.py                  # Environment variables
│   ├── requirements.txt
│   ├── Dockerfile
│   │
│   ├── api/                       # REST API for dashboard
│   │   ├── __init__.py
│   │   ├── patients.py            # Patient CRUD endpoints
│   │   ├── schedules.py           # Schedule CRUD endpoints
│   │   ├── compliance.py          # Compliance data endpoints
│   │   ├── dashboard.py           # Dashboard overview endpoints
│   │   ├── exercises.py           # Exercise library endpoints
│   │   └── auth.py                # Firebase auth middleware
│   │
│   ├── agent/                     # Google ADK Agent
│   │   ├── __init__.py
│   │   ├── root_agent.py          # Main coordinator agent
│   │   ├── tools.py               # All agent tools (functions)
│   │   └── prompts.py             # System prompts
│   │
│   ├── bot/                       # Telegram bot
│   │   ├── __init__.py
│   │   ├── handler.py             # Webhook handler + ADK bridge
│   │   ├── commands.py            # /start /help /skip /status etc
│   │   └── templates.py           # Message templates
│   │
│   ├── analysis/                  # Video analysis
│   │   ├── __init__.py
│   │   ├── medicine.py            # Medicine video analysis
│   │   ├── exercise.py            # Exercise video analysis (MediaPipe + Gemini)
│   │   ├── pose.py                # MediaPipe pose utilities
│   │   └── frames.py              # Video frame extraction
│   │
│   ├── scheduler/                 # Reminder engine
│   │   ├── __init__.py
│   │   ├── reminder_engine.py     # Check schedules, send reminders
│   │   ├── followup_engine.py     # Follow-up and missed task logic
│   │   └── summary_engine.py      # Daily summary generation
│   │
│   ├── services/                  # Shared services
│   │   ├── __init__.py
│   │   ├── firestore.py           # Firestore client + helpers
│   │   ├── storage.py             # GCS upload/download/signed URLs
│   │   ├── compliance_scorer.py   # Scoring logic
│   │   └── alert_engine.py        # Alert rule evaluation
│   │
│   └── models/                    # Pydantic models
│       ├── __init__.py
│       ├── patient.py
│       ├── schedule.py
│       ├── reminder.py
│       ├── compliance.py
│       └── alert.py
│
├── frontend/
│   ├── package.json
│   ├── next.config.js
│   ├── tailwind.config.js
│   │
│   ├── app/
│   │   ├── layout.tsx             # Root layout with nav
│   │   ├── page.tsx               # Redirect to dashboard
│   │   ├── login/
│   │   │   └── page.tsx           # Doctor login
│   │   ├── dashboard/
│   │   │   ├── page.tsx           # Overview: all patients + stats
│   │   │   └── loading.tsx
│   │   ├── patients/
│   │   │   ├── page.tsx           # Patient list
│   │   │   ├── new/
│   │   │   │   └── page.tsx       # Add patient form
│   │   │   └── [id]/
│   │   │       ├── page.tsx       # Patient detail + compliance
│   │   │       ├── schedules/
│   │   │       │   └── new/
│   │   │       │       └── page.tsx  # Create schedule form
│   │   │       └── compliance/
│   │   │           └── page.tsx   # Compliance timeline
│   │   └── alerts/
│   │       └── page.tsx           # Alert list
│   │
│   ├── components/
│   │   ├── ui/                    # shadcn/ui components
│   │   ├── PatientCard.tsx
│   │   ├── ComplianceCalendar.tsx
│   │   ├── ComplianceTimeline.tsx
│   │   ├── VideoPlayer.tsx
│   │   ├── AnalysisResult.tsx
│   │   ├── ScheduleForm.tsx
│   │   ├── AlertBadge.tsx
│   │   └── Navbar.tsx
│   │
│   └── lib/
│       ├── firebase.ts            # Firebase client init
│       ├── api.ts                 # API client (fetch wrapper)
│       └── types.ts               # TypeScript types matching backend models
│
├── firebase.json                  # Firebase config
├── firestore.rules                # Security rules
├── .env.example
└── README.md
```

## FIRESTORE DATABASE SCHEMA

```
Collection: doctors
Document fields:
  - name: string
  - email: string
  - practice_name: string
  - created_at: timestamp

Collection: patients
Document fields:
  - name: string
  - age: number
  - phone: string
  - telegram_chat_id: string (set during onboarding)
  - doctor_id: string
  - condition: string
  - notes: string
  - status: "pending_onboarding" | "active" | "paused"
  - onboarding_code: string (6 char random)
  - overall_compliance_score: number (0-100)
  - created_at: timestamp

Collection: schedules
Document fields:
  - patient_id: string
  - doctor_id: string
  - task_type: "medicine" | "exercise"
  - task_name: string
  - dosage: string (medicine only)
  - target_sets: number (exercise only)
  - target_reps: number (exercise only)
  - instruction_video_url: string (exercise only)
  - special_instructions: string
  - frequency: "daily"
  - times: array of strings ["08:00", "20:00"]
  - start_date: date
  - end_date: date
  - is_active: boolean
  - created_at: timestamp

Collection: reminders
Document fields:
  - schedule_id: string
  - patient_id: string
  - doctor_id: string
  - task_type: string
  - task_name: string
  - scheduled_time: timestamp
  - sent_at: timestamp
  - status: "pending" | "sent" | "responded" | "missed"
  - followup_count: number (0, 1, or 2)
  - video_gcs_url: string
  - compliance_record_id: string
  - created_at: timestamp

Collection: compliance_records
Document fields:
  - reminder_id: string
  - schedule_id: string
  - patient_id: string
  - doctor_id: string
  - task_type: string
  - task_name: string
  - scheduled_time: timestamp
  - completed_at: timestamp
  - status: "completed" | "completed_late" | "partial" | "missed" | "unclear" | "invalid"
  - delay_minutes: number
  - ai_analysis: map
      - person_detected: boolean
      - action_detected: boolean
      - reps_completed: number (exercise)
      - form_score: number (exercise, 0-100)
      - form_feedback: string (exercise)
      - confidence: number (0-1)
  - video_url: string
  - doctor_notes: string
  - doctor_override_status: string
  - created_at: timestamp

Collection: alerts
Document fields:
  - doctor_id: string
  - patient_id: string
  - type: "missed_task" | "low_compliance" | "side_effect"
  - severity: "high" | "medium" | "low"
  - title: string
  - message: string
  - is_read: boolean
  - created_at: timestamp
```

## GOOGLE ADK AGENT SETUP

Create ONE root agent with tools. Do NOT use sub-agents for POC. Keep it simple.

```python
# backend/agent/root_agent.py

from google.adk import Agent

root_agent = Agent(
    name="medcompanion",
    model="gemini-1.5-pro",
    instruction="""You are MedCompanion, a patient compliance assistant.

    You receive events about patients and use your tools to handle them.

    WHEN PATIENT SENDS A VIDEO:
    1. Use get_pending_reminder to find what task the video is for
    2. If task_type is "medicine": use analyze_medicine_video
    3. If task_type is "exercise": use analyze_exercise_video
    4. Use save_compliance_record to store the result
    5. Use send_telegram_message to respond to the patient with results
    6. Use get_next_task to tell them what's coming next

    WHEN PATIENT SENDS A TEXT MESSAGE:
    - If it sounds like a side effect report: use log_side_effect
    - If it's a question about their schedule: use get_patient_schedule
    - Otherwise: respond helpfully via send_telegram_message

    PERSONALITY:
    - Warm, encouraging, never judgmental
    - Use emojis sparingly
    - Keep messages under 150 words
    - Never give medical advice
    - Never identify or verify specific medicines
    
    STATUS RULES:
    - Video received within 30 min of reminder = "completed"
    - Video received 30-180 min late = "completed_late"  
    - Exercise with <80% reps = "partial"
    - No clear person/action in video = "unclear" (ask to resend)
    - No video after 3 hours = "missed"
    """,

    tools=[
        # Define these in backend/agent/tools.py
        # Each tool is a Python function with docstring
        "get_pending_reminder",
        "analyze_medicine_video", 
        "analyze_exercise_video",
        "save_compliance_record",
        "send_telegram_message",
        "get_next_task",
        "get_patient_schedule",
        "log_side_effect",
    ]
)
```

## AGENT TOOLS — IMPLEMENT THESE AS PYTHON FUNCTIONS

Each tool is a function decorated with ADK's FunctionTool.
Each function MUST have a clear docstring (ADK uses it to decide when to call the tool).

```python
# backend/agent/tools.py

# Tool 1: get_pending_reminder(patient_id: str) -> dict
# Query Firestore for the most recent reminder with status "sent" for this patient
# Return: {reminder_id, task_type, task_name, scheduled_time, target_reps, target_sets}

# Tool 2: analyze_medicine_video(video_path: str) -> dict
# Extract 5 frames from video
# Send to Gemini 1.5 Pro with prompt asking ONLY:
#   - Is a person visible? (bool)
#   - Do they appear to take medicine? (bool)  
#   - Confidence score (0-1)
# Return: {person_detected, action_detected, confidence}

# Tool 3: analyze_exercise_video(video_path: str, exercise_name: str, target_reps: int) -> dict
# Extract frames at 3fps for MediaPipe
# Run MediaPipe pose estimation on each frame
# Compute joint angles, count reps using peak detection
# Also send 12 sampled frames to Gemini for form evaluation
# Return: {reps_counted, form_score, form_feedback, confidence}

# Tool 4: save_compliance_record(reminder_id: str, status: str, analysis: dict) -> dict
# Write to Firestore compliance_records collection
# Update the reminder status to "responded"
# Update patient overall_compliance_score
# Return: {record_id, saved: true}

# Tool 5: send_telegram_message(chat_id: str, message: str) -> dict
# Send text message via Telegram Bot API
# Return: {sent: true, message_id}

# Tool 6: get_next_task(patient_id: str) -> dict
# Query schedules for this patient, find next upcoming task
# Return: {task_name, task_type, scheduled_time} or {none: true}

# Tool 7: get_patient_schedule(patient_id: str) -> dict
# Return all active schedules for this patient
# Return: {schedules: [{task_name, task_type, times, ...}]}

# Tool 8: log_side_effect(patient_id: str, description: str) -> dict
# Create alert in Firestore with type "side_effect" and severity "high"
# Return: {logged: true}
```

## VIDEO ANALYSIS DETAILS

### Medicine Video Analysis
```
Input: 5 frames extracted evenly from video
Model: Gemini 1.5 Pro
Prompt: "Is a real person visible? Do they appear to take medicine? 
         Return JSON: {person_detected: bool, action_detected: bool, confidence: float}"
That's it. Keep it simple.
```

### Exercise Video Analysis
```
Step 1: Extract frames at 3fps
Step 2: Run MediaPipe Pose on each frame
Step 3: Compute joint angles (knee, hip, shoulder, elbow)
Step 4: Count reps using scipy.signal.find_peaks on the primary joint angle
Step 5: Send 12 sampled frames to Gemini with prompt:
        "Patient is doing {exercise_name}. Target: {reps} reps.
         Rate form 0-100. Give one positive and one improvement note.
         Return JSON: {form_score, positive_feedback, improvement_feedback}"
Step 6: Combine MediaPipe rep count + Gemini form score
```

## TELEGRAM BOT FLOW

### Onboarding
```
1. Doctor creates patient on dashboard → gets onboarding link: t.me/MedCompanionBot?start=CODE
2. Patient clicks link, bot receives /start CODE
3. Bot looks up CODE in patients collection
4. If valid: save telegram_chat_id to patient document, set status to "active"
5. Send welcome message explaining how it works
```

### Reminder (triggered by Cloud Scheduler every minute)
```
1. Query all active schedules where current time matches a scheduled time
2. Check no reminder already sent for this schedule+date+time
3. Create reminder document with status "pending"
4. Send Telegram message: "Time to take {medicine_name}" or "Time for {exercise_name}"
5. If exercise and has instruction_video_url: also send the video
6. Update reminder status to "sent"
7. Create Cloud Task for 30-min follow-up
8. Create Cloud Task for 3-hour missed check
```

### Video Received
```
1. Telegram webhook receives video message
2. Download video from Telegram, upload to GCS
3. Look up patient by telegram_chat_id
4. Pass to ADK agent: "Patient {id} sent video. Path: {path}. Chat: {chat_id}"
5. Agent orchestrates analysis + response + database update using tools
```

### Follow-up (triggered by Cloud Task)
```
1. Check if reminder status is still "sent" (not yet responded)
2. If yes: send follow-up message
3. If followup_count >= 2 and still no response after 3 hours: mark as missed
```

## DASHBOARD PAGES — BUILD THESE

### 1. Login Page
- Email + password form
- Firebase Auth
- Redirect to /dashboard on success

### 2. Dashboard Overview (/dashboard)
- Top stats: total patients, tasks today, completed, missed
- Patient cards sorted by compliance score (lowest first)
- Each card shows: name, condition, compliance %, trend arrow, today's task status
- Color coded: green (>80%), yellow (50-80%), red (<50%)

### 3. Patient List (/patients)
- Table: name, condition, compliance score, status, last activity
- Search bar
- "Add Patient" button

### 4. Add Patient (/patients/new)  
- Form: name, age, phone, telegram username, condition, notes
- On submit: create patient in Firestore, generate 6-char onboarding code
- Show onboarding link: t.me/MedCompanionBot?start={code}

### 5. Patient Detail (/patients/[id])
- Patient info header
- Active schedules list with "Add Schedule" button
- Compliance calendar (grid of days, color coded)
- Today's tasks list with status badges
- Click any task → modal showing: video player, AI analysis, doctor notes field

### 6. Add Schedule (/patients/[id]/schedules/new)
- Task type selector: Medicine or Exercise
- Medicine form: name, dosage, times[], special instructions, date range
- Exercise form: name, sets, reps, times[], instruction video upload, date range
- On submit: create schedule in Firestore

### 7. Alerts (/alerts)
- List of alerts sorted by date (newest first)
- Each shows: patient name, alert type, message, severity badge
- Click to mark as read
- Click patient name to go to patient detail

## API ENDPOINTS (FastAPI)

```
POST   /api/auth/login              Firebase auth token verification
GET    /api/patients                List doctor's patients
POST   /api/patients                Create patient
GET    /api/patients/{id}           Get patient detail
PUT    /api/patients/{id}           Update patient
GET    /api/patients/{id}/schedules      List schedules
POST   /api/patients/{id}/schedules      Create schedule
DELETE /api/schedules/{id}                Delete schedule
GET    /api/patients/{id}/compliance     Compliance summary + records
GET    /api/compliance/{id}/video-url    Get signed GCS video URL
PUT    /api/compliance/{id}/override     Doctor override status
PUT    /api/compliance/{id}/notes        Add doctor notes
GET    /api/dashboard/overview           Today's stats
GET    /api/alerts                       List alerts
PUT    /api/alerts/{id}/read             Mark alert read
POST   /api/webhook/telegram             Telegram webhook endpoint
POST   /api/internal/check-reminders     Called by Cloud Scheduler
POST   /api/internal/send-followup       Called by Cloud Tasks
```

## ENVIRONMENT VARIABLES NEEDED

```
GCP_PROJECT_ID=
GCS_VIDEO_BUCKET=
TELEGRAM_BOT_TOKEN=
GOOGLE_AI_API_KEY=
FIREBASE_PROJECT_ID=
```

## POC SCOPE — BUILD ONLY THIS

For the proof of concept, build the happy path:

1. Doctor logs in, adds a patient, creates a medicine schedule and an exercise schedule
2. Patient onboards via Telegram bot link
3. At scheduled time, bot sends medicine reminder
4. Patient sends video, AI confirms, dashboard shows "completed"
5. At scheduled time, bot sends exercise reminder with instruction video
6. Patient sends exercise video, AI counts reps + scores form, dashboard shows result
7. If patient doesn't respond in 30 min, bot sends one follow-up
8. If no response in 3 hours, dashboard shows "missed"
9. Doctor sees all of this on the dashboard with compliance scores

SKIP FOR POC:
- Weekly reports
- Email notifications  
- Bulk import
- Exercise library (doctor types exercise name manually)
- Advanced analytics charts
- /skip and /report commands (just /start, /help, /status)
- Multi-timezone support (use one timezone)
- Video retention auto-delete

## BUILD ORDER

1. Set up project structure, Firebase, GCS, environment
2. Firestore schemas and basic CRUD services
3. FastAPI with patient + schedule endpoints  
4. Telegram bot with /start onboarding flow
5. Reminder engine (Cloud Scheduler check + send)
6. Video receive handler (download + upload to GCS)
7. Medicine video analysis (Gemini frame analysis)
8. Exercise video analysis (MediaPipe + Gemini)
9. ADK agent with all tools wired up
10. Connect bot video handler → ADK agent → tools → response
11. Follow-up and missed task logic
12. Compliance scoring
13. Next.js dashboard: login + patient list + add patient
14. Dashboard: add schedule + patient detail with compliance
15. Dashboard: overview page with stats
16. Alerts
17. End-to-end testing

## IMPORTANT RULES

- Keep code simple and readable
- One file should not exceed 300 lines — split if needed
- Use Pydantic models for all request/response validation
- Use async/await everywhere (FastAPI + Telegram bot + ADK are all async)
- Handle errors gracefully — bot should never crash on bad input
- Log everything important with Python logging module
- Firestore queries should use indexes (create composite indexes as needed)
- All GCS video URLs should be signed URLs with 1-hour expiry
- Never expose patient data without Firebase Auth verification
- Telegram webhook must verify the request is from Telegram
```

