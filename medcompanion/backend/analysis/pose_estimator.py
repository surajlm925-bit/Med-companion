import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
import cv2
import math
import os
import urllib.request
from typing import Dict, Any


# Pose landmark indices (same numbering as the old enum)
class PL:
    LEFT_SHOULDER = 11
    RIGHT_SHOULDER = 12
    LEFT_ELBOW = 13
    RIGHT_ELBOW = 14
    LEFT_WRIST = 15
    RIGHT_WRIST = 16
    LEFT_HIP = 23
    RIGHT_HIP = 24
    LEFT_KNEE = 25
    RIGHT_KNEE = 26
    LEFT_ANKLE = 27
    RIGHT_ANKLE = 28


# Model will be downloaded to same folder as this file
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "pose_landmarker/pose_landmarker_lite/float16/1/"
    "pose_landmarker_lite.task"
)
MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pose_landmarker.task")


def ensure_model() -> str:
    """Download the pose landmarker model if not present. Returns model path."""
    if not os.path.exists(MODEL_PATH):
        print(f"Downloading pose landmarker model to {MODEL_PATH}...")
        os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        print("Pose model download complete.")
    return MODEL_PATH


def calculate_angle(a, b, c) -> float:
    """
    Calculate angle at point b given three landmarks a-b-c.
    Each landmark has .x and .y attributes.
    """
    radians = math.atan2(c.y - b.y, c.x - b.x) - \
              math.atan2(a.y - b.y, a.x - b.x)
    angle = abs(math.degrees(radians))
    if angle > 180:
        angle = 360 - angle
    return round(angle, 1)


def extract_pose_data(video_path: str) -> Dict[str, Any]:
    """
    Extract pose landmarks from every 3rd frame of a video
    using MediaPipe Tasks API (compatible with Python 3.12+).
    
    Runs entirely locally on CPU. No API calls. Zero cost.
    Auto-downloads the model file (~4MB) on first run.
    """
    # Ensure model is downloaded
    model_path = ensure_model()

    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        return {
            "angles": {},
            "total_frames_processed": 0,
            "fps": 0,
            "duration_seconds": 0,
            "person_detected": False,
        }

    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    total_frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    all_angles = {
        "left_knee": [],
        "right_knee": [],
        "left_hip": [],
        "right_hip": [],
        "left_elbow": [],
        "right_elbow": [],
        "left_shoulder": [],
        "right_shoulder": [],
    }

    frame_index = 0
    frames_processed = 0

    # Configure the pose landmarker with VIDEO running mode
    base_options = mp_python.BaseOptions(model_asset_path=model_path)
    options = vision.PoseLandmarkerOptions(
        base_options=base_options,
        running_mode=vision.RunningMode.VIDEO,
        min_pose_detection_confidence=0.5,
        min_tracking_confidence=0.5,
    )

    with vision.PoseLandmarker.create_from_options(options) as landmarker:

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            frame_index += 1

            # Process every 3rd frame for speed
            if frame_index % 3 != 0:
                continue

            frames_processed += 1

            # Resize for speed if frame is large
            h, w = frame.shape[:2]
            if w > 640:
                scale = 640 / w
                frame = cv2.resize(frame, (640, int(h * scale)))

            # Convert BGR to RGB for MediaPipe
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            # Create MediaPipe Image from numpy array
            mp_image = mp.Image(
                image_format=mp.ImageFormat.SRGB,
                data=rgb,
            )

            # Calculate timestamp in milliseconds for VIDEO mode
            timestamp_ms = int(frame_index * 1000 / fps)

            # Detect pose
            result = landmarker.detect_for_video(mp_image, timestamp_ms)

            # Skip if no person detected
            if not result.pose_landmarks or len(result.pose_landmarks) == 0:
                continue

            # Get first person's landmarks
            lm = result.pose_landmarks[0]

            # Calculate joint angles
            all_angles["left_knee"].append(
                calculate_angle(lm[PL.LEFT_HIP], lm[PL.LEFT_KNEE], lm[PL.LEFT_ANKLE])
            )
            all_angles["right_knee"].append(
                calculate_angle(lm[PL.RIGHT_HIP], lm[PL.RIGHT_KNEE], lm[PL.RIGHT_ANKLE])
            )
            all_angles["left_hip"].append(
                calculate_angle(lm[PL.LEFT_SHOULDER], lm[PL.LEFT_HIP], lm[PL.LEFT_KNEE])
            )
            all_angles["right_hip"].append(
                calculate_angle(lm[PL.RIGHT_SHOULDER], lm[PL.RIGHT_HIP], lm[PL.RIGHT_KNEE])
            )
            all_angles["left_elbow"].append(
                calculate_angle(lm[PL.LEFT_SHOULDER], lm[PL.LEFT_ELBOW], lm[PL.LEFT_WRIST])
            )
            all_angles["right_elbow"].append(
                calculate_angle(lm[PL.RIGHT_SHOULDER], lm[PL.RIGHT_ELBOW], lm[PL.RIGHT_WRIST])
            )
            all_angles["left_shoulder"].append(
                calculate_angle(lm[PL.LEFT_ELBOW], lm[PL.LEFT_SHOULDER], lm[PL.LEFT_HIP])
            )
            all_angles["right_shoulder"].append(
                calculate_angle(lm[PL.RIGHT_ELBOW], lm[PL.RIGHT_SHOULDER], lm[PL.RIGHT_HIP])
            )

    cap.release()

    duration = total_frame_count / fps if fps > 0 else 0

    return {
        "angles": all_angles,
        "total_frames_processed": frames_processed,
        "fps": fps,
        "duration_seconds": round(duration, 1),
        "person_detected": any(len(v) > 0 for v in all_angles.values()),
    }
