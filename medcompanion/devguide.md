# MedCompanion Developer Guide

Welcome to the MedCompanion Developer Guide. This document contains all the necessary information for a development team taking over or contributing to the project. It complements the `README.md` and `SETUP_GUIDE.md` by focusing on architecture details, security insights, and the feature roadmap.

## 1. System Architecture Diagram

MedCompanion uses a modern decoupled architecture:

- **Frontend:** React 18 single-page application built with Vite. Components are styled with Tailwind CSS. State management handles API syncing via `@tanstack/react-query`.
- **Backend:** FastAPI (Python) serving REST APIs. It handles all business logic, interacts with the SQLite database (for local POC) or PostgreSQL (in production), and manages AI integrations.
- **AI Integrations:** Google Gemini 2.0 Flash handles complex tasks like video compliance scoring (in conjunction with OpenCV/MediaPipe) and prescription analysis.
- **Bot Interface:** Telegram Bot webhook processes patient incoming texts and videos asynchronously.

## 2. Critical Security & Architecture Review

For a production deployment, the current codebase (built as a POC) needs several security and architecture upgrades:

### High Priority (Critical)
- **Authentication & Authorization:** The current system hardcodes the doctor ID (`doctor-1`). You MUST implement a robust authentication layer (e.g., OAuth2 with JWT tokens) to secure the API. Each API call must derive the `doctor_id` from the decoded token.
- **Database Scaling:** The local SQLite database (`medcompanion.db`) is strictly for POC/dev. Production environments should use a concurrent relational database like PostgreSQL to prevent database locks.
- **Data Isolation (Multi-tenant):** MedCompanion is designed as a single-instance, multi-tenant application where multiple doctors manage their own patients. Ensure RLS (Row Level Security) or strict query filtering by `doctor_id` is enforced on every database query to prevent data leakage between clinicians. Separate VPS instances per doctor are too expensive and hard to maintain.

### Medium Priority
- **Rate Limiting:** Implement rate limiters (e.g., `slowapi`) on AI endpoints (`/api/agent/analyze-prescription`, `/api/agent/chat`) to prevent abuse and manage API costs.
- **Cloud Storage:** Local video storage (`/videos` and `/uploads/task_videos`) will fail on ephemeral container deployments. Migrate file storage to Google Cloud Storage (GCS) or AWS S3. Validate file types and enforce size limits natively before processing.
- **CORS Configuration:** Restrict the FastAPI CORS middleware in `main.py` from allowing `*` origins to only allow your verified frontend domains.
- **Secret Management:** Never commit API keys. Use a vault service (like Google Secret Manager or AWS Secrets Manager) instead of `.env` files in production.

## 3. Directory Structure and Patterns

- `backend/api/` - Contains FastAPI routers grouped by domain (`patients.py`, `schedules.py`, `agent.py`).
- `backend/db/` - Contains the SQLAlchemy database models (`models.py`) and connection logic (`database.py`). Note the unified fields (e.g., `task_name`, `times` JSON arrays for schedules).
- `backend/services/crud.py` - Core data access layer.
- `backend/bot/` - Telegram Webhook handlers. Look at `commands.py` for `/start` and `/status` processing.
- `frontend/src/api/` - Axios clients that mirror the FastAPI endpoints.
- `frontend/src/pages/` - React components structured around major routes.

## 4. Feature Roadmap (What More Can Be Done?)

To enhance the doctor and patient experience, consider the following future pipeline items:

1. **AI Post-Submission Video Analysis:** When a patient submits an exercise video, the AI should auto-analyze the rep count and form, assigning a 0-100 score before the doctor even views it.
2. **Smart Alert Escalations:** Build logic that detects 2+ consecutively missed tasks and automatically changes patient status or alerts the doctor to place a follow-up call.
3. **Doctor Analytics Dashboard:** Aggregate patient compliance cohorts visually (e.g., bar charts for weekly adherence trends).
4. **Protocol Templates:** Expand the Task Library into "Protocols" (e.g., "Standard 4-Week Knee Rehab") that bundles multiple exercises and schedules them at once.
5. **Carer Mode:** Add a secondary Telegram contact for a family member to receive daily compliance summaries.

## 5. Development Workflow

1. Always use structured `migrate_and_seed.py` scripts for database schema changes to avoid losing test data.
2. When creating new API endpoints, maintain standard RESTful practices and update the `crud.py` layer.
3. Frontend state should rely heavily on `react-query` to manage loading and error states efficiently.

---
*For environment configuration, see the updated `.env.example` in both frontend and backend directories.*
