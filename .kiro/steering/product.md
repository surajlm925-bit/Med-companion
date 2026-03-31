# MedCompanion — Product Overview

MedCompanion is an AI-powered patient medication and exercise compliance tracking system for clinicians.

## Two Interfaces

- **Doctor Dashboard** (React web app): Manage patients, create medication/exercise schedules, review AI-analyzed compliance videos, override AI scores, and receive automated alerts.
- **Patient Interface** (Telegram bot): Zero-install UX. Patients receive reminders, submit video proof of task completion, and report side effects via chat.

## Core Flows

1. Doctor adds a patient → system generates a 6-character onboarding code.
2. Patient sends `/start <CODE>` to the Telegram bot → account linked.
3. Scheduler sends reminders at scheduled times → patient replies with video.
4. AI pipeline (Gemini + MediaPipe) analyzes the video → compliance record created.
5. Alert engine monitors for missed tasks, low compliance (<50%), or side effects → notifies doctor.

## Key Concepts

- `Schedule`: A recurring task (medicine or exercise) assigned to a patient with one or more daily times.
- `Reminder`: A single instance of a scheduled task at a specific datetime.
- `ComplianceRecord`: The outcome of a reminder — includes video URL, AI analysis, and optional doctor override.
- `Alert`: Auto-generated notification for the doctor based on compliance thresholds.
- `TaskTemplate`: Reusable exercise template in the doctor's library.

## Current State

This is a POC. Doctor authentication is hardcoded (`DOC_ID = "doctor-1"`). No multi-tenancy is enforced at the API level yet.
