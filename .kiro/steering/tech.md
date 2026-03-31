# MedCompanion — Tech Stack

## Backend (Python)

- **Framework**: FastAPI 0.115 with async/await
- **Server**: Uvicorn with standard extras
- **Database**: SQLite via SQLAlchemy 2.0 (ORM, not raw SQL)
- **Validation**: Pydantic v2 (`model_dump`, `model_dump(exclude_none=True)`)
- **Config**: `pydantic-settings` with `.env` file, accessed via `get_settings()` (cached with `@lru_cache`)
- **Telegram Bot**: `python-telegram-bot` 21.x (webhook mode, not polling)
- **AI / Agent**: Google ADK (`google-adk`) + `google-generativeai` (Gemini 1.5 Pro)
- **Video Analysis**: OpenCV headless + MediaPipe Pose + `scipy.signal.find_peaks`
- **HTTP Client**: `httpx` for async outbound requests
- **Fallback AI**: OpenAI SDK + OpenRouter

## Frontend (JavaScript)

- **Framework**: React 18 (JSX, not TSX — project uses `.jsx`)
- **Build Tool**: Vite 6
- **Styling**: Tailwind CSS v3 + `tailwind-merge` + `tailwindcss-animate`
- **UI Components**: Radix UI primitives wrapped in shadcn-style components (in `src/components/ui/`)
- **Routing**: React Router v6
- **Data Fetching**: TanStack Query v5
- **HTTP**: Axios
- **Forms**: React Hook Form + Zod
- **Icons**: Lucide React
- **Charts**: Recharts

## Common Commands

### Backend
```bash
# From medcompanion/backend/
uvicorn main:app --reload --port 8000

# Install deps
pip install -r requirements.txt

# Run tests
cd medcompanion && pytest
```

### Frontend
```bash
# From medcompanion/frontend/
npm run dev        # Dev server on :5173
npm run build      # Production build
npm run lint       # ESLint check
npm run lint:fix   # ESLint auto-fix
```

## Environment Variables

Backend `.env` (at `medcompanion/backend/.env`):
- `DATABASE_URL` — defaults to `sqlite:///./medcompanion.db`
- `TELEGRAM_BOT_TOKEN`
- `GOOGLE_AI_API_KEY` — also exported as `GOOGLE_API_KEY` for ADK
- `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`
- `BACKEND_URL`, `FRONTEND_URL`, `TIMEZONE`

Frontend `.env` (at `medcompanion/frontend/.env`):
- Firebase web app config keys (see `.env.example`)

## API

- Base path: `/api/...`
- Swagger UI available at `http://localhost:8000/docs` when running locally
- Telegram webhook: `POST /api/webhook/telegram`
- Internal scheduler triggers: `POST /api/internal/check-reminders`, `POST /api/internal/send-followup`
