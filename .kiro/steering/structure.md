# MedCompanion — Project Structure

## Root Layout

```
medcompanion/
├── backend/        # FastAPI Python application
├── frontend/       # React/Vite web application
├── tests/          # Pytest test suite (runs against backend)
├── uploads/        # Local video upload storage (gitignored)
├── videos/         # Served static videos
├── .env            # Shared env (backend reads this)
└── medcompanion.db # SQLite database file
```

## Backend (`medcompanion/backend/`)

```
backend/
├── main.py                  # FastAPI app, router registration, lifespan
├── config.py                # Settings via pydantic-settings (get_settings())
├── api/                     # Route handlers — one file per resource
│   ├── patients.py          # CRUD for patients
│   ├── schedules.py         # CRUD for schedules
│   ├── compliance.py        # Compliance record endpoints
│   ├── dashboard.py         # Aggregated dashboard stats
│   ├── alerts.py            # Alert management
│   ├── tasks.py             # Task template library
│   ├── agent.py             # AI agent chat endpoint
│   ├── admin.py             # Admin utilities
│   └── dev_testing.py       # Dev/debug endpoints (not for production)
├── db/
│   ├── database.py          # SQLAlchemy engine, session, Base
│   └── models.py            # All ORM models (Patient, Schedule, Reminder, ComplianceRecord, Alert, TaskTemplate)
├── models/                  # Pydantic request/response schemas (mirrors db/models.py structure)
├── services/
│   ├── crud.py              # All DB read/write operations (used by api/ routers)
│   ├── alert_engine.py      # Alert generation logic
│   ├── compliance_scorer.py # Compliance score calculation
│   └── storage.py           # Local file storage helpers
├── agent/
│   ├── root_agent.py        # Google ADK agent definition
│   ├── tools.py             # Agent tool functions
│   └── prompts.py           # System prompts
├── bot/
│   ├── handler.py           # Telegram webhook dispatcher
│   ├── commands.py          # /start and other bot commands
│   └── templates.py         # Message text templates
├── analysis/
│   ├── medicine.py          # Gemini-based medicine ingestion detection
│   ├── exercise.py          # MediaPipe + Gemini exercise analysis
│   ├── pose.py              # MediaPipe pose extraction helpers
│   ├── frames.py            # OpenCV frame extraction
│   └── openai_fallback.py   # Fallback analysis via OpenAI/OpenRouter
└── scheduler/
    ├── reminder_engine.py   # Polls for due reminders and sends Telegram messages
    ├── followup_engine.py   # Handles 3-hour follow-up / missed task logic
    └── summary_engine.py    # Daily summary generation
```

## Frontend (`medcompanion/frontend/src/`)

```
src/
├── App.jsx              # Root component, router setup, QueryClientProvider
├── main.jsx             # React DOM entry point
├── index.css            # Global styles / Tailwind base
├── api/                 # Axios API client modules — one file per backend resource
│   └── client.js        # Base Axios instance (sets baseURL, auth headers)
├── pages/               # Top-level route components
│   ├── Dashboard.jsx
│   ├── Patients.jsx
│   ├── PatientDetail.jsx
│   ├── NewPatient.jsx
│   ├── NewSchedule.jsx
│   ├── Alerts.jsx
│   ├── Tasks.jsx
│   └── Settings.jsx
├── components/
│   ├── layout/          # AppLayout, sidebar, nav
│   ├── dashboard/       # Dashboard-specific components
│   └── ui/              # shadcn-style Radix UI components (do not modify directly)
├── lib/
│   ├── query-client.js  # TanStack Query client instance
│   ├── utils.js         # cn() and other shared utilities
│   └── app-params.js    # App-wide constants
└── hooks/               # Custom React hooks
```

## Conventions

- Backend routers use `prefix="/api/<resource>"` and are registered in `main.py`.
- All DB access goes through `services/crud.py` — routers do not query the DB directly.
- Pydantic schemas live in `models/` (separate from ORM models in `db/models.py`).
- Frontend API calls are organized in `src/api/` — one module per backend resource, using the shared Axios `client.js`.
- UI primitives in `src/components/ui/` are shadcn-generated — prefer extending over modifying them.
- Timestamps are stored as ISO strings in SQLite, not native datetime columns.
- UUIDs are used as primary keys for all models, generated via `generate_uuid()` in `db/models.py`.
