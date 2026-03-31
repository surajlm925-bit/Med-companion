import cv2
import os
from typing import List
from services.storage import resolve_local_uri


def extract_n_frames(video_path: str, n: int = 5) -> List[str]:
    """
    Extract evenly-spaced frames from a video file.
    Returns list of file paths to saved frame images.
    
    Args:
        video_path: Path to the video file
        n: Maximum number of frames to extract (default 5)
    
    Returns:
        List of file paths to extracted JPEG frame images
    """
    try:
        resolved_path = resolve_local_uri(video_path)
    except Exception:
        resolved_path = video_path

    if resolved_path.startswith("local://"):
        from config import get_settings
        settings = get_settings()
        resolved_path = os.path.join(settings.video_storage_dir, resolved_path.replace("local://", ""))

    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"Extracting frames from: {resolved_path}, exists: {os.path.exists(resolved_path)}")

    cap = cv2.VideoCapture(resolved_path)
    
    if not cap.isOpened():
        return []
    
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    if total_frames == 0:
        cap.release()
        return []
    
    # Pick evenly spaced frame indices
    if total_frames <= n:
        indices = list(range(total_frames))
    else:
        indices = [int(i * total_frames / n) for i in range(n)]
    
    extracted = []
    
    for idx in indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ret, frame = cap.read()
        
        if not ret:
            continue
        
        # Resize to max 512px wide to save API tokens
        h, w = frame.shape[:2]
        if w > 512:
            scale = 512 / w
            new_w = 512
            new_h = int(h * scale)
            frame = cv2.resize(frame, (new_w, new_h))
        
        # Save frame as JPEG
        frame_filename = f"{resolved_path}_frame_{idx}.jpg"
        cv2.imwrite(frame_filename, frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        
        import base64
        with open(frame_filename, "rb") as f:
            b64_str = base64.b64encode(f.read()).decode("utf-8")
            extracted.append(b64_str)
            
        try:
            os.remove(frame_filename)
        except OSError:
            pass
    
    cap.release()
    return extracted


def cleanup_frames(frame_paths: List[str]) -> None:
    """Delete extracted frame files after analysis."""
    for path in frame_paths:
        try:
            if os.path.exists(path):
                os.remove(path)
        except OSError:
            pass
