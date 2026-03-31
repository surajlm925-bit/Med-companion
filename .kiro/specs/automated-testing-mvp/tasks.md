# POC Testing Tasks

## Tasks

- [ ] 1. Start backend and verify it runs
  - Run `uvicorn main:app --reload --port 8000`
  - Verify Swagger UI at http://localhost:8000/docs
  - Check for errors in logs

- [ ] 2. Start frontend and verify it runs
  - Run `npm run dev`
  - Verify app at http://localhost:5173
  - Check browser console for errors

- [ ] 3. Test API endpoints
  - GET /api/patients
  - GET /api/dashboard/stats
  - GET /api/schedules

- [ ] 4. Test Telegram bot commands
  - /start with valid code
  - /help
  - /status

- [ ] 5. Test video upload and analysis
  - Upload a test video
  - Verify analysis completes
  - Verify compliance record created

- [ ] 6. Test end-to-end flow
  - Doctor creates patient
  - Patient onboards via Telegram
  - Patient submits video
  - Verify compliance tracking works

- [ ] 7. Test compliance scoring
  - Create patient with tasks
  - Verify score calculation
  - Verify alert generation

- [ ] 8. Final check
  - Review all logs for errors
  - Verify database has data
  - Confirm app is functional
