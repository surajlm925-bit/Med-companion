# POC Testing Requirements

## Overview
Simple smoke tests to verify the MedCompanion MVP is working correctly.

## Requirements

### 1. Backend starts successfully
- Run `uvicorn main:app --reload --port 8000` from backend directory
- Verify no errors on startup
- Verify Swagger UI available at http://localhost:8000/docs

### 2. Frontend starts successfully
- Run `npm run dev` from frontend directory
- Verify app available at http://localhost:5173
- Verify no console errors

### 3. Database connection works
- Verify SQLite database file exists at `medcompanion.db`
- Verify tables are created (patients, schedules, reminders, compliance_records, alerts)

### 4. API endpoints respond
Test these key endpoints:
- GET /api/patients - returns list of patients
- GET /api/dashboard/stats - returns dashboard statistics
- GET /api/schedules - returns list of schedules

### 5. Telegram bot commands work
Test these commands:
- /start with valid onboarding code
- /help - returns help message
- /status - returns patient status

### 6. Video analysis pipeline works
- Upload a test video
- Verify frames are extracted
- Verify MediaPipe pose detection works
- Verify Gemini analysis returns results

### 7. Compliance scoring works
- Create a patient with completed tasks
- Verify compliance score is calculated correctly
- Verify alerts are generated when compliance drops below 50%

### 8. End-to-end flow works
Test the full patient journey:
1. Doctor creates patient
2. Patient receives onboarding code
3. Patient starts bot with code
4. Patient receives reminder
5. Patient submits video
6. AI analyzes video
7. Compliance record created
8. Doctor sees updated dashboard

## Success Criteria
- All 8 requirements pass
- No critical errors in logs
- App is functional for basic use cases
