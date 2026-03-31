# 💊 MedCompanion

**MedCompanion** is an AI-powered patient medication & exercise compliance tracking system. It combines a clinician-facing web dashboard with a patient-facing Telegram bot to monitor adherence, evaluate performance using AI video analysis, and alert doctors to missed tasks or patient-reported side effects.

---

## ⚡ Features

### For Doctors (Dashboard)
- **Patient Management:** Add patients and generate secure 6-character Telegram onboarding codes.
- **Schedule Management:** Create recurring schedules for both **Medications** (e.g., take 1 pill at 08:00) and **Physical Therapy Exercises** (e.g., do 3 sets of 10 squats at 10:00).
- **Compliance Tracking:** View chronological compliance records for every task.
- **AI Verification Review:** 
  - Watch the video clips submitted by patients.
  - Review AI-calculated compliance scores.
  - See automatic rep-counting and form-scoring for exercises.
  - Provide manual overrides and secure clinical notes on any record.
- **Alert System:** Receive automated, prioritized alerts for consecutive missed tasks, overall low compliance (< 50%), or patient-reported side effects.

### For Patients (Telegram Bot)
- **Zero-Friction UI:** No app to download. Patients interact entirely via Telegram.
- **Automated Reminders:** Receive proactive messages when it's time for a medication or exercise.
- **Simple Proof of Work:** Reply to the reminder using Telegram's built-in video recording. 
- **Intelligent Feedback:**
  - Receive real-time encouragement.
  - Get feedback on exercise form (e.g., "Good effort! I counted 8/10 reps. Try keeping your back straighter.")
- **Side Effect Reporting:** Send text messages describing symptoms (e.g., "I feel dizzy") which the AI agent automatically classifies and escalates to the doctor.

---

## 🏗 System Architecture

MedCompanion is split into a **Frontend** (React Panel) and a **Backend** (FastAPI).

### 1. Frontend (Vite + React + Tailwind)
A modern, responsive React 18 single-page application.
- **Authentication:** Firebase Auth (Email/Password)
- **Styling:** Tailwind CSS + Radix UI standard components
- **Routing:** React Router v6
- **State Management:** React Context + TanStack Query

### 2. Backend (FastAPI + Python 3.14)
A high-performance asynchronous REST API and notification engine.
- **Database:** Firebase Firestore (NoSQL)
- **File Storage:** Google Cloud Storage (GCS) for securely storing patient video uploads.
- **Bot Engine:** `python-telegram-bot` serving webhooks to process incoming messages/videos.
- **Scheduling Engine:** Internal chron-jobs to dispatch reminders and handle 3-hour timeout follow-ups.

### 3. AI Analysis Pipeline
Handling patient video submissions requires sophisticated analysis. The backend uses the **Google ADK (Agent Development Kit)** powered by `gemini-1.5-pro` to orchestrate tool calls.

- **Medicine Videos:** 
  - OpenCV extracts 5 keyframes.
  - Gemini 1.5 Pro analyzes the frames sequentially to detect if a human is visible and if an ingestion action occurred.
- **Exercise Videos:**
  - OpenCV extracts frames at 30 FPS.
  - Google MediaPipe Pose analyzes every frame to extract multi-dimensional joint angle time-series data.
  - `scipy.signal.find_peaks` counts exact repetitions based on exercise-specific primary joint angles.
  - Gemini 1.5 Pro analyzes 12 evenly-spaced keyframes to calculate a 0-100 "Form Score" and generate verbal clinical feedback.

---

## 📂 Project Structure

```text
medcompanion/
├── SETUP_GUIDE.md         # Detailed instructions for running locally
├── README.md              # This file
├── backend/
│   ├── main.py            # FastAPI application entry point
│   ├── config.py          # Environment variables management
│   ├── requirements.txt   # Python dependencies
│   ├── api/               # REST API route handlers
│   ├── agent/             # Google ADK agent and tools
│   ├── bot/               # Telegram bot webhook handlers & templates
│   ├── analysis/          # Video analysis (Gemini + MediaPipe + OpenCV)
│   ├── scheduler/         # Reminder & Follow-up engines
│   ├── services/          # Firestore, GCS, and alerting wrappers
│   └── models/            # Pydantic data validation models
└── frontend/              # Web application
    ├── src/
    │   ├── api/           # Axios API clients
    │   ├── components/    # Reusable React components
    │   ├── lib/           # AuthContext & Firebase Init
    │   └── pages/         # Dashboard, Patient Details, Login
    ├── package.json       # Node dependencies
    └── vite.config.js     # Bundler configuration
```

---

## 🚀 Getting Started

To get the project running locally, you will need to provision a Firebase project, a Telegram Bot, and a Google AI API key. 

Due to the number of external services required, the setup process is documented in a dedicated guide.

👉 **Please see [SETUP_GUIDE.md](./SETUP_GUIDE.md) for step-by-step local installation instructions.**


python "D:\Work Code\Ai adhearence\medcompanion\backend\reset_test_data.py"
