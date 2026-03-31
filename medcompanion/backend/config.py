"""
config.py — Environment variable management for MedCompanion backend.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

import os
from pathlib import Path

# Base directory for the project
BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(BASE_DIR / ".env", ".env"), env_file_encoding="utf-8")

    # Database
    database_url: str = f"sqlite:///{os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'medcompanion.db')}"

    # Local Storage
    video_storage_dir: str = "./videos"

    # Telegram
    telegram_bot_token: str = ""
    ngrok_url: str = ""


    # OpenAI Fallback
    openai_api_key: str = ""

    # Groq (Primary)
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    # App
    backend_url: str = "http://localhost:8000"
    frontend_url: str = "http://localhost:5173"
    timezone: str = "Asia/Kolkata"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    return settings
