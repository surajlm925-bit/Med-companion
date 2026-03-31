# POC Testing Design

## Approach
Simple manual smoke tests to verify the app is working.

## Test Setup

### Prerequisites
- Python 3.11+ installed
- Node.js 20+ installed
- `.env` file configured in `medcompanion/backend/`
- Required dependencies installed

### Test Environment
- Backend: `cd medcompanion/backend && pip install -r requirements.txt`
- Frontend: `cd medcompanion/frontend && npm install`

## Test Execution

### 1. Backend Test
```bash
cd medcompanion/backend
uvicorn main:app --reload --port 8000
```
- Open http://localhost:8000/docs in browser
- Verify Swagger UI loads
- Check logs for errors

### 2. Frontend Test
```bash
cd medcompanion/frontend
npm run dev
```
- Open http://localhost:5173 in browser
- Verify app loads
- Check browser console for errors

### 3. API Tests (using curl or Postman)
```bash
# Test patients endpoint
curl http://localhost:8000/api/patients

# Test dashboard stats
curl http://localhost:8000/api/dashboard/stats

# Test schedules
curl http://localhost:8000/api/schedules
```

### 4. Telegram Bot Test
- Open Telegram
- Find your bot
- Send `/start <onboarding_code>`
- Send `/help`
- Send `/status`

### 5. Video Analysis Test
- Upload a test video through the API
- Check backend logs for analysis progress
- Verify compliance record is created

### 6. End-to-End Test
Follow the full patient journey manually through the UI and Telegram bot.

## Success Criteria
- All tests pass without errors
- App is functional for basic use cases
