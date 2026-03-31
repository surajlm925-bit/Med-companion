"""
services/storage.py — Local Storage helpers for video upload/download.
"""
import logging
import os
import shutil
from pathlib import Path

from config import get_settings

logger = logging.getLogger(__name__)


def get_video_dir() -> Path:
    settings = get_settings()
    video_dir = Path(settings.video_storage_dir)
    video_dir.mkdir(parents=True, exist_ok=True)
    return video_dir


async def upload_video(local_path: str, destination_blob: str) -> str:
    """Copy a local file to the videos directory. Returns the local URI/path."""
    video_dir = get_video_dir()
    dest_path = video_dir / destination_blob
    
    # Ensure subdirectories exist
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    
    shutil.copy(local_path, dest_path)
    logger.info(f"Saved video to local storage: {dest_path}")
    return f"local://{destination_blob}"


async def upload_video_bytes(content: bytes, destination_blob: str, content_type: str = "video/mp4") -> str:
    """Save bytes to the videos directory. Returns the local URI."""
    video_dir = get_video_dir()
    dest_path = video_dir / destination_blob
    
    # Ensure subdirectories exist
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(dest_path, "wb") as f:
        f.write(content)
    logger.info(f"Saved video bytes to local storage: {dest_path}")
    return f"local://{destination_blob}"


async def get_signed_url(local_uri: str, expiry_minutes: int = 60) -> str:
    """Return a web-accessible URL for the frontend."""
    # Convert local://path/to/vid.mp4 -> http://localhost:8000/videos/path/to/vid.mp4
    settings = get_settings()
    path = local_uri.replace("local://", "")
    return f"{settings.backend_url}/videos/{path}"


async def download_to_temp(local_uri: str, local_temp_path: str) -> str:
    """Copy a local storage file to a temp path for analysis."""
    source_path = resolve_local_uri(local_uri)
    shutil.copy(source_path, local_temp_path)
    logger.info(f"Copied {source_path} → {local_temp_path}")
    return local_temp_path


def resolve_local_uri(local_uri: str) -> str:
    """Convert local://blob_path to an absolute filesystem path."""
    if not local_uri.startswith("local://"):
        return local_uri
    
    video_dir = get_video_dir()
    blob_path = local_uri.replace("local://", "")
    full_path = video_dir / blob_path
    return str(full_path.absolute())
