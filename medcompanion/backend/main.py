import os
import sys

# Load config.ini if it exists (for laptop/demo installs)
_config_ini = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'config.ini')
if os.path.exists(_config_ini):
    with open(_config_ini) as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith('#') and '=' in _line:
                _key, _value = _line.split('=', 1)
                _key = _key.strip()
                _value = _value.strip()
                if _value and 'paste' not in _value.lower() and 'your' not in _value.lower():
                    os.environ.setdefault(_key, _value)

"""
main.py — MedCompanion FastAPI application entry point.
"""
import logging
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse

from config import get_settings
from fastapi.staticfiles import StaticFiles
from db.database import engine, Base

# Routers
from api import patients, schedules, compliance, dashboard, alerts, admin, tasks, agent, dev_testing
from bot.handler import handle_telegram_webhook
from scheduler.reminder_engine import check_reminders
from scheduler.followup_engine import send_followup

async def _reminder_loop():
    """Background loop that checks for due reminders every 30 seconds."""
    import asyncio
    # Wait 10 seconds after startup before first check
    await asyncio.sleep(10)
    while True:
        try:
            await check_reminders()
        except Exception as e:
            logging.getLogger("scheduler").error(f"Reminder check failed: {e}")
        await asyncio.sleep(30)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup."""
    import asyncio
    
    logger.info("Starting MedCompanion backend...")
    
    # Initialize SQLite database
    logger.info(f"Connecting to database at: {settings.database_url}")
    Base.metadata.create_all(bind=engine)
    logger.info("SQLite Database initialized ✓")

    # Register Telegram webhook
    if settings.telegram_bot_token and settings.ngrok_url:
        from telegram import Bot
        try:
            bot = Bot(token=settings.telegram_bot_token)
            webhook_url = f"{settings.ngrok_url.rstrip('/')}/api/webhook/telegram"
            await bot.set_webhook(url=webhook_url)
            logger.info(f"Telegram webhook registered: {webhook_url} ✓")
        except Exception as e:
            logger.error(f"Failed to register Telegram webhook: {e}")
    else:
        logger.warning("Telegram webhook NOT registered — NGROK_URL or TELEGRAM_BOT_TOKEN missing in config.ini")

    # Start the reminder scheduler background task
    reminder_task = asyncio.create_task(_reminder_loop())
    logger.info("Reminder scheduler started (every 30s) ✓")
    
    yield
    
    # Cancel the background task on shutdown
    reminder_task.cancel()
    try:
        await reminder_task
    except asyncio.CancelledError:
        pass
    logger.info("Shutting down.")


settings = get_settings()

app = FastAPI(
    title="MedCompanion API",
    version="0.1.0",
    description="AI Patient Compliance Agent — backend API",
    lifespan=lifespan,
)

# ── Static Files (Local Video Storage) ───────────────────────────────────────
import os
os.makedirs("videos", exist_ok=True)
os.makedirs("uploads/task_videos", exist_ok=True)
app.mount("/videos", StaticFiles(directory="videos"), name="videos")
app.mount("/task-videos", StaticFiles(directory="uploads/task_videos"), name="task-videos")

# ── CORS (POC Mode) ──────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal Server Error", "error": str(exc)},
        headers={
            "Access-Control-Allow-Origin": request.headers.get("Origin", "http://localhost:5173"),
            "Access-Control-Allow-Credentials": "true"
        }
    )

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(patients.router)
app.include_router(schedules.router)
app.include_router(compliance.router)
app.include_router(dashboard.router)
app.include_router(alerts.router)
app.include_router(admin.router)
app.include_router(tasks.router)
app.include_router(agent.router)
app.include_router(dev_testing.router)


# ── Telegram Webhook ─────────────────────────────────────────────────────────
@app.post("/api/webhook/telegram")
async def telegram_webhook(request: Request):
    """Receives updates from Telegram and routes to the bot handler."""
    try:
        data = await request.json()
        logger.info(f"Incoming Telegram Webhook Update: {data}")
        asyncio.create_task(handle_telegram_webhook(data))
        return {"ok": True}
    except Exception as e:
        logger.error(f"Telegram webhook error: {e}")
        return JSONResponse(status_code=200, content={"ok": False, "error": str(e)})


# ── Internal Scheduler Endpoints ─────────────────────────────────────────────
@app.post("/api/internal/check-reminders")
async def trigger_check_reminders():
    """Called by Cloud Scheduler every minute to send due reminders."""
    await check_reminders()
    return {"ok": True}


@app.post("/api/internal/send-followup")
async def trigger_send_followup(request: Request):
    """Called by Cloud Tasks to send follow-up or mark task as missed."""
    body = await request.json()
    await send_followup(
        reminder_id=body["reminder_id"],
        action=body.get("action", "followup"),
    )
    return {"ok": True}


# ── Health Check ─────────────────────────────────────────────────────────────
@app.get("/health")
async def health():
    return {"status": "ok", "service": "medcompanion-backend"}


# ── Serve React Frontend (must be LAST route) ────────────────────────────────
_static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
if os.path.exists(_static_dir):
    _assets_dir = os.path.join(_static_dir, "assets")
    if os.path.exists(_assets_dir):
        app.mount("/assets", StaticFiles(directory=_assets_dir), name="static-assets")

    @app.get("/{full_path:path}")
    async def _serve_frontend(full_path: str):
        """Catch-all: serve React frontend for non-API routes."""
        file_path = os.path.join(_static_dir, full_path)
        if full_path and os.path.exists(file_path) and os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(_static_dir, "index.html"))
